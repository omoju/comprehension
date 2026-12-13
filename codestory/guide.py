"""The guide: a model walks the person asked to approve through the change, and every sentence says what it rests on.

    .venv/bin/python codestory/guide.py stories/<story> [--force] [--dry-run]

Reads what approve.py computes with no model (each line of the spec set against the run, what the change does that
no line asks for, the changed places no run reaches), the story's chapter facts, and, when `gh` can see it, what
happened on the pull request. Asks the model once for:

    arrival     how the change got here and what other tools and reviewers did
    stops       one per thing on the page, in the order a person's attention should go; for each: what this does,
                why it matters, where to look, what could go wrong, what is the person's to decide
    questions   what to ask the person at the end, each with its answer on the page

Every sentence is {text, ground, cite}. The ground is one of six:

    run       shown by the traced run       cite: a test whose run is on that stop's screen
    count     counted from the run          cite: a number this page computed, which the sentence must state
    read      read in the spec or the code  cite: a line of the spec, or a file and lines that exist after the change
    told      said by someone, unchecked    cite: the pull request description, a review, the checks, a note on the page
    guess     the model's own inference     no cite
    unknown   the model does not know       no cite

The check is code: every stop is there exactly once (the guide orders the list and cannot shorten it), every cite
resolves, no sentence goes without a ground, and a question's answer rests on the run or on something read. A failed
check goes back to the model in the same conversation, at most REPAIRS times; then the stage exits non-zero and
approve.py draws the page without a guide. Writes guide.json and guide.response*.json.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import env  # noqa: F401
import llm
from approve import page_data, story_data

REPAIRS = 2
GROUNDS = ("run", "read", "told", "count", "guess", "unknown")
PARTS = ("doing", "why", "look", "risk", "yours")
TOLD = ("description", "review", "checks", "note")

CITE = {"type": "object", "additionalProperties": False, "required": ["test", "spec", "file", "lines", "source"],
        "properties": {k: {"type": ["string", "null"]} for k in ("test", "spec", "file", "lines", "source")}}
SENTENCE = {"type": "object", "additionalProperties": False, "required": ["text", "ground", "cite"],
            "properties": {"text": {"type": "string"}, "ground": {"type": "string", "enum": list(GROUNDS)}, "cite": CITE}}
SENTENCES = {"type": "array", "items": SENTENCE}
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["arrival", "stops", "questions"], "properties": {
    "arrival": SENTENCES,
    "stops": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["id", *PARTS],
                                         "properties": {"id": {"type": "string"}, **{p: SENTENCES for p in PARTS}}}},
    "questions": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["stop", "question", "answer", "wrong", "ground", "cite"],
        "properties": {"stop": {"type": "string"}, "question": {"type": "string"}, "answer": {"type": "string"},
                       "wrong": {"type": "array", "items": {"type": "string"}},
                       "ground": {"type": "string", "enum": ["run", "read"]}, "cite": CITE}}}}}
ANSWER_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["answer"], "properties": {"answer": SENTENCES}}

RULES = """Every sentence you write is an object {text, ground, cite}. The ground says what the sentence rests on:

- "run": the traced run shows it. cite.test is the exact label of a test listed under that stop. Only for what the
  account of that run actually says happened.
- "read": you read it in the spec or in the code. cite.spec is the id of a spec line, or cite.file and cite.lines
  ("start-end") name lines of a changed function listed in the context.
- "told": someone said it and nothing here checks it. cite.source is "description" (the pull request description),
  "review" (a reviewer or a comment), "checks" (the checks on the pull request) or "note" (a note on the page).
- "count": the page counted it from the run, and the number is in "counts" in the context. cite.source is the key of
  that count ("spec_not_run", "unreached" or "unchanged_tests"), and the sentence states that count's number. One
  count per sentence. Use this, not "told", whenever you state one of those numbers.
- "guess": your own inference. Anything about what could go wrong, what something is for, or what usually happens
  is a guess unless the run or a line you can cite shows it. No cite.
- "unknown": you do not know, and you say so. No cite.

Set every cite field you do not use to null. Never dress a guess as "run" or "read": a wrong ground is worse than
a missing sentence. One claim per sentence, so that one ground fits it."""

SYSTEM = f"""You guide a person who has been asked to approve a change that an agent or another engineer made. They
asked for the change. They are skilled and they may not know this code base. Their attention is the scarce thing: you
tell them where to put it and why, and you leave the decision to them.

You are given what a deterministic tool computed from a real traced run of the change: each thing the spec asks for,
set against the run; what the change does that the spec does not ask for; and the changed places no run reaches.
You cannot remove anything from that list. You choose the order.

{RULES}

Write:

1. "arrival": 3 to 6 sentences on how the change got here: what the description says it is, what reviewers and
   automated tools did or did not do, how much of it the tests reach. If there is no review or no automated review
   in the context, say so plainly.

2. "stops": exactly one for every id in "stop_ids", in the order the person's attention should go: first what most
   needs a person (asked for and run by nothing; where the run and the spec differ; a note that leaves a judgment
   open; work nobody asked for; changed code nothing ran), last what the run settles. For each stop, five parts,
   each a list of 1 or 2 short sentences:
   - "doing": what this part of the change does, in terms of what a user or the owner would see.
   - "why": why it matters to the person approving.
   - "look": where to look to check it for themselves: which run on that screen, which line of the spec, which lines.
   - "risk": what could go wrong if nobody looks. Concrete: what would break, for whom. Almost always a guess.
   - "yours": the decision that is the person's to make here, put as the question they must answer. Never the answer.

3. "questions": 3 to 5 questions to put to the person before they decide, to show they followed. Each rests on one
   stop, has one right answer that the run or a cited line shows (ground "run" or "read", with its cite), and three
   wrong answers a person who skimmed might pick. Ask about what happened and what was or was not checked, not
   about names in the code.

Plain language. Short sentences. Say what a thing is before you use its name; put a name from the code in
backticks. Do not name people. Do not tell the person whether to approve."""

ASK_SYSTEM = f"""You are the guide on an approval page. A person asked to approve a change is looking at one stop and
asks you a question. Answer from the context you are given: the spec, what the traced run showed, the guide already
on the page, and the chapter of the change's story for this stop. They are skilled and may not know the code base.

{RULES}

Answer in 1 to 5 short sentences, as {{"answer": [sentence, ...]}}. If the context does not settle it, say so with
ground "unknown" and say what would settle it (a run, a line to read). Do not tell the person whether to approve.
Do not name people."""


def pull_request(repo: str, number) -> dict:
    """What happened on the pull request, as far as `gh` can see. Authors are reduced to person or bot."""
    if not number:
        return {}
    r = subprocess.run(["gh", "pr", "view", str(number), "--repo", repo, "--json", "body,reviews,comments,statusCheckRollup"],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return {}
    raw = json.loads(r.stdout)
    who = lambda x: "bot" if (x.get("author") or {}).get("login", "").endswith("[bot]") else "person"  # noqa: E731
    return {"description": (raw.get("body") or "")[:6000],
            "reviews": [{"by": who(x), "state": x.get("state"), "body": (x.get("body") or "")[:600]} for x in raw.get("reviews") or []],
            "comments": [{"by": who(x), "body": (x.get("body") or "")[:600]} for x in raw.get("comments") or []],
            "checks": [{"name": x.get("name") or x.get("context"), "result": x.get("conclusion") or x.get("state")}
                       for x in raw.get("statusCheckRollup") or []]}


def context(story: Path, page: dict, pr: dict | None = None) -> dict:
    """What a cite may point at."""
    changes = json.loads((story / "changes.json").read_text())
    data = story_data(story)
    head = data["repo"]["head"]
    lengths = {k.split(":", 1)[1]: len(v.splitlines()) for k, v in data["files"].items() if k.startswith(head + ":")}
    told = {"note"} if page["spec"].get("caveat") or any(r.get("note") for r in page["rows"]) else set()
    if pr is None:
        saved = story / "guide.json"
        told |= set(json.loads(saved.read_text()).get("meta", {}).get("told", [])) if saved.exists() else set()
    else:
        told |= {k for k, v in (("description", pr.get("description")), ("review", pr.get("reviews") or pr.get("comments")),
                                ("checks", pr.get("checks"))) if v}
    return {"lengths": lengths, "told": told,
            "functions": [{"file": p, "name": f["name"], "lines": f"{f['head'][0]}-{f['head'][1]}"}
                          for p, c in changes["files"].items() for f in c["functions"] if f.get("head")]}


ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()


def number_word(n: int) -> str | None:
    if 0 <= n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10 - 2] + ("-" + ONES[n % 10] if n % 10 else "")
    return None


def says_number(text: str, n: int) -> bool:
    """Does the sentence state this number, as digits or as a word?"""
    words = re.findall(r"[a-z]+(?:-[a-z]+)?|\d+", text.lower().replace(",", ""))
    return str(n) in words or number_word(n) in words


def counts(page: dict) -> dict:
    """What the page counts from the run, with no model: the numbers a "count" sentence may state."""
    asked = [r for r in page["rows"] if r["group"] == "asked"]
    return {"spec_not_run": {"number": sum(r["status"] == "notrun" for r in asked), "of": len(asked),
                             "what": "things the spec asks for that no changed test runs"},
            "unreached": {"number": len(page["unrun"]), "what": "changed places that no run reaches"},
            "unchanged_tests": {"number": page["unchanged"]["passing"], "of": page["unchanged"]["count"],
                                "what": "tests whose result the change did not move, that pass"}}


def stop_ids(page: dict) -> list[str]:
    return [r["id"] for r in page["rows"]] + (["unrun"] if page["unrun"] else [])


def sentence_errors(s: dict, where: str, tests: set, page: dict, ctx: dict) -> list[str]:
    """Why this sentence's ground does not hold, if it does not."""
    if not isinstance(s, dict) or not (s.get("text") or "").strip():
        return [f"{where}: an empty sentence"]
    g, cite = s.get("ground"), s.get("cite") or {}
    used = {k for k, v in cite.items() if v}
    if g not in GROUNDS:
        return [f"{where}: no ground"]
    if g == "run":
        if cite.get("test") not in tests:
            return [f"{where}: ground \"run\" cites test {cite.get('test')!r}, which is not a run on this stop"
                    + (f" (its runs: {sorted(tests)})" if tests else " (this stop has no run; use read, told, guess or unknown)")]
    elif g == "read":
        specs = {r["id"] for r in page["rows"] if r["group"] == "asked"}
        if cite.get("spec"):
            if cite["spec"] not in specs:
                return [f"{where}: ground \"read\" cites spec line {cite['spec']!r}; the spec lines are {sorted(specs)}"]
        elif cite.get("file"):
            m = re.fullmatch(r"(\d+)-(\d+)", cite.get("lines") or "")
            n = ctx["lengths"].get(cite["file"])
            if n is None or not m or not 1 <= int(m[1]) <= int(m[2]) <= n:
                return [f"{where}: ground \"read\" cites {cite['file']}:{cite.get('lines')}, which is not lines of a file after the change"]
        else:
            return [f"{where}: ground \"read\" needs cite.spec, or cite.file with cite.lines"]
    elif g == "count":
        n = counts(page).get(cite.get("source"))
        if n is None:
            return [f"{where}: ground \"count\" cites {cite.get('source')!r}; the counts are {sorted(counts(page))}"]
        if not says_number(s["text"], n["number"]):
            return [f"{where}: ground \"count\" cites {cite['source']!r}, which is {n['number']}, and the sentence does not say {n['number']}"]
    elif g == "told":
        if cite.get("source") not in ctx["told"]:
            return [f"{where}: ground \"told\" cites source {cite.get('source')!r}; available here: {sorted(ctx['told']) or 'none'}"]
    elif used:
        return [f"{where}: ground {g!r} takes no cite"]
    return []


def check(guide: dict, page: dict, ctx: dict) -> list[str]:
    errors = []
    tests_of = {r["id"]: {u["test"]["label"] for u in r["runs"]} for r in page["rows"]}
    tests_of["unrun"] = set()
    every = set().union(*tests_of.values())
    want, got = stop_ids(page), [s.get("id") for s in guide.get("stops", [])]
    for i in want:
        if got.count(i) != 1:
            errors.append(f"stops: {i!r} appears {got.count(i)} times; every id in stop_ids appears exactly once")
    errors += [f"stops: {i!r} is not on the page" for i in got if i not in want]
    if not 3 <= len(guide.get("arrival", [])) <= 6:
        errors.append("arrival: 3 to 6 sentences")
    for k, s in enumerate(guide.get("arrival", [])):
        errors += sentence_errors(s, f"arrival[{k}]", every, page, ctx)
    for stop in guide.get("stops", []):
        for part in PARTS:
            if not 1 <= len(stop.get(part) or []) <= 2:
                errors.append(f"stop {stop.get('id')}.{part}: 1 or 2 sentences")
            for k, s in enumerate(stop.get(part) or []):
                errors += sentence_errors(s, f"stop {stop.get('id')}.{part}[{k}]", tests_of.get(stop.get("id"), set()), page, ctx)
    qs = guide.get("questions", [])
    if not 3 <= len(qs) <= 5:
        errors.append("questions: 3 to 5")
    for k, q in enumerate(qs):
        where = f"questions[{k}]"
        if q.get("stop") not in want:
            errors.append(f"{where}: stop {q.get('stop')!r} is not on the page")
            continue
        if q.get("ground") not in ("run", "read"):
            errors.append(f"{where}: the answer must rest on the run or on something read")
        errors += sentence_errors({"text": q.get("answer"), "ground": q.get("ground"), "cite": q.get("cite")}, where,
                                  tests_of[q["stop"]], page, ctx)
        wrong = q.get("wrong") or []
        if len(set(wrong)) != 3 or q.get("answer") in wrong:
            errors.append(f"{where}: three different wrong answers, none of them the answer")
    return errors


def soften(sentences: list[dict], tests: set, page: dict, ctx: dict) -> int:
    """A live answer cannot be sent back for repair: a ground that does not hold becomes a guess. Returns how many."""
    n = 0
    for s in sentences:
        if sentence_errors(s, "", tests, page, ctx):
            s["ground"], s["cite"] = "guess", {k: None for k in CITE["properties"]}
            n += 1
    return n


def brief(story: Path, page: dict, ctx: dict, pr: dict) -> dict:
    """What the model is given: the page's own computed content, nothing it could not show the person."""
    outline = json.loads((story / "outline.json").read_text())
    return {
        "change": {"title": page["title"], "repository": page["repo"]["name"], "size": page["size"]},
        "spec": {"source": page["spec"]["source"]["title"], "asked": page["spec"]["asked"], "note_on_page": page["spec"].get("caveat")},
        "stop_ids": stop_ids(page),
        "stops": [{"id": r["id"], "group": "asked for in the spec" if r["group"] == "asked" else "done by the change, asked for by no line of the spec",
                   "status": r["status"], "says": r["says"], "why_not_run": r.get("why"), "note_on_page": r.get("note"),
                   "runs": [{"test": u["test"]["label"], "tried": u.get("tried") or u.get("given") or u["name"],
                             "happened": u.get("happened") or f"before the change {u['before']}, after it {u['after']}"
                             + (f"; the spec expects {u['expect']}" if u.get("expect") else ""),
                             "test_before": u["test"]["before"], "test_after": u["test"]["after"]} for u in r["runs"]]}
                  for r in page["rows"]]
        + ([{"id": "unrun", "says": "Changed places no run reaches", "places": page["unrun"]}] if page["unrun"] else []),
        "tests_unchanged": page["unchanged"],
        "counts": counts(page),
        # GUIDE_WITHOUT_STORY=1 leaves the story's chapters out of the brief, so a guide can be written for a version
        # whose story was not rewritten (pre-registration 3: the same brief shape for all four versions).
        **({} if os.environ.get("GUIDE_WITHOUT_STORY") else {"chapters_of_the_story": [
            {"title": c["title"], "facts": c.get("facts", [])} for c in outline.get("chapters", [])]}),
        "changed_functions": ctx["functions"],
        "pull_request": pr or "gh could not read the pull request; nothing is known about its description, reviews or checks",
        "told_sources_available": sorted(ctx["told"]),
    }


def main(story: Path, force: bool, dry_run: bool) -> int:
    out = story / "guide.json"
    page = page_data(story)
    if out.exists() and not force:
        errors = check(json.loads(out.read_text()), page, context(story, page))
        if not errors:
            print(f"{out} passes its check; --force to ask again")
            return 0
    pr = pull_request(page["repo"]["name"], page.get("number"))
    ctx = context(story, page, pr)
    content = [{"type": "text", "text": json.dumps(brief(story, page, ctx, pr), indent=1, ensure_ascii=False)
                + "\n\nWrite the guide for this change."}]
    messages: list[dict] = [{"role": "user", "content": content}]
    if dry_run:
        (story / "guide.prompt.md").write_text(f"# system\n\n{SYSTEM}\n\n# user\n\n{content[0]['text']}")
        print(f"prompt written ({len(SYSTEM) + len(content[0]['text']):,} characters)")
        return 0
    print(f"model: {llm.describe()}")
    cost = 0.0
    for attempt in range(REPAIRS + 1):
        try:
            reply = llm.ask(SYSTEM, messages, schema=SCHEMA, max_tokens=16000, effort="medium")
        except Exception as e:  # no guide is written; the page is drawn without one
            print(f"the model call failed, nothing written: {type(e).__name__}: {str(e)[:300]}", file=sys.stderr)
            return 1
        (story / f"guide.response{'.repair%d' % attempt if attempt else ''}.json").write_text(json.dumps(reply.record(), indent=1))
        cost += reply.cost or 0
        guide = json.loads(reply.text)
        errors = check(guide, page, ctx)
        print(f"attempt {attempt + 1}: {len(guide.get('stops', []))} stops, {len(guide.get('questions', []))} questions, "
              f"{len(errors)} errors, ${reply.cost or 0:.2f}")
        if not errors:
            guide["meta"] = {"provider": reply.provider, "model": reply.model, "cost": round(cost, 4), "told": sorted(ctx["told"]),
                             "repairs": attempt}
            out.write_text(json.dumps(guide, indent=1, ensure_ascii=False) + "\n")
            print(out)
            return 0
        for e in errors:
            print("  " + e)
        messages += [{"role": "assistant", "content": reply.text},
                     {"role": "user", "content": "The check failed. Fix exactly these and return the whole guide again:\n- " + "\n- ".join(errors)}]
    print("the guide still fails its check; nothing written", file=sys.stderr)
    return 1


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    sys.exit(main(Path(args[0]).resolve(), "--force" in sys.argv, "--dry-run" in sys.argv))
