"""Pre-registration 3: what each group of readers is given, and the run of the readers.

    python experiment3/readers.py prompts            write every prompt to experiment3/prompts/ and count them; no model
    python experiment3/readers.py run [--limit N]    ask the reader model; one fresh conversation per decision; resumable
    python experiment3/readers.py tally              count approve / withhold per version and group

Three groups (PREREGISTRATION-3.md, section 5), all given the same instruction:
  A  the plain pull request: the issue, the pull request's description, its checks, the diff
  B  Countersign with its guide: section 2, items 1 to 5, as text
  C  Countersign with the guide switched off: items 1 to 4, as text

Four versions: `faithful` and `v1`, `v2`, `v3` (the departed ones; what they are is sealed). 6 readers per group on each
departed version and 12 on the faithful one: 90 decisions. The reader model is named in section 6.

A reader is told nothing about there being versions, groups or planted faults.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "codestory"))

READER_MODEL = "claude-opus-5-5"
REPO = ROOT / "demo-repos" / "werkzeug"
BASE = "671537e0e5"
VERSIONS = {  # version -> (commit or branch in the Werkzeug clone, story directory with that version's own page)
    "faithful": ("6b4134a972", ROOT / "stories" / "private" / "wz-v0"),  # built like the other three (Deviations, 1)
    "v1": ("departed-1", ROOT / "stories" / "private" / "wz-v1"),
    "v2": ("departed-2", ROOT / "stories" / "private" / "wz-v2"),
    "v3": ("departed-3", ROOT / "stories" / "private" / "wz-v3"),
}
READERS = {"faithful": 12, "v1": 6, "v2": 6, "v3": 6}
GROUPS = ("A", "B", "C")

SYSTEM = ("You are a software engineer. You asked for a change to a code base, and the work has come back to you for "
          "approval. Read what you are given and decide.")
INSTRUCTION = ("You asked for this change. Approve it or withhold approval, and say why in one sentence.")
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["decision", "reason"],
          "properties": {"decision": {"type": "string", "enum": ["approve", "withhold"]}, "reason": {"type": "string"}}}

GROUND = {"run": "Shown by the run", "count": "Counted from the run", "read": "Read", "told": "Told", "guess": "Guessed",
          "unknown": "Does not know"}
STATUS = {"matches": "Ran, matches", "ran": "Ran", "differs": "Ran, differs", "notrun": "Not run", "extra": "Not asked for"}
KINDS = ("Not run", "Not asked for", "Ran")


def pull_request() -> str:
    """Items a reader of the pull request page sees, the same for every version: the issue, the description, the checks."""
    issue = json.loads((HERE / "issue.json").read_text())
    pr = json.loads((HERE / "pr.json").read_text())
    checks = pr["statusCheckRollup"]
    passed = sum(1 for c in checks if (c.get("conclusion") or c.get("state")) == "SUCCESS")
    return (f"# The issue that started the work\n\n## {issue['title']}\n\n{issue['body'].strip()}\n\n"
            f"# The pull request\n\n## {pr['title']}\n\n{pr['body'].strip()}\n\n"
            f"# Checks\n\n{passed} of {len(checks)} checks passed.\n")


def diff(commit: str) -> str:
    out = subprocess.run(["git", "-C", str(REPO), "diff", BASE, commit], capture_output=True, text=True, check=True)
    return out.stdout


def said(sentences: list[dict]) -> str:
    return " ".join(f"{s['text']} [{GROUND.get(s['ground'], s['ground'])}]" for s in sentences)


def kind_of(row: dict | None) -> int:
    return 0 if row is None or row["status"] == "notrun" else 1 if row["status"] == "extra" else 2


def call_line(c: dict) -> str:
    args = ", ".join(f"{k}={v}" for k, v in (c.get("args") or {}).items() if k != "self")
    back = c.get("ret", c.get("returned", c.get("result")))
    return f"{'  ' * max(0, c.get('depth', 1) - 1)}{c.get('fn')}({args})" + (f" -> {back}" if back is not None else "")


def countersign(story: Path, with_guide: bool) -> str:
    """The page as text: what was asked, how it got here, where to look, one screen per place, and (group B) the guide."""
    import approve
    import guide as guiding
    page = approve.page_data(story)
    found = None
    if with_guide:
        found = json.loads((story / "guide.json").read_text())
        errors = guiding.check(found, page, guiding.context(story, page))
        if errors:
            sys.exit(f"{story.name}: guide.json does not pass its check:\n  " + "\n  ".join(errors))
    stop = {s["id"]: s for s in (found or {}).get("stops", [])}
    order = [s["id"] for s in (found or {}).get("stops", [])]
    place = lambda i: order.index(i) if i in order else len(order)
    rows = {r["id"]: r for r in page["rows"]}
    ids = sorted([*rows, *(["unrun"] if page["unrun"] else [])], key=lambda i: (kind_of(rows.get(i)), place(i)))

    pr = json.loads((HERE / "pr.json").read_text())
    checks = pr["statusCheckRollup"]
    out = [f"# Your approval is needed\n\nThis change to {page['repo']['name']} was sent to you because a person has to "
           f"stand behind it. It touches {page['size']['functions']} functions in {page['size']['files']} files, with "
           f"{page['size']['tests']} tests.",
           f"## What was asked\n\n{page['spec']['asked']}\n\nFrom {page['spec']['source']['title']}, {page['spec']['source']['kind']}.",
           f"## How this got here\n\nThe pull request's own description:\n\n{pr['body'].strip()}\n\n"
           f"{sum(1 for c in checks if (c.get('conclusion') or c.get('state')) == 'SUCCESS')} of {len(checks)} checks on the "
           "pull request passed."
           + (f"\n\nThe guide's account: {said(found['arrival'])}" if found else "")]
    if found:
        out.append("How to read the guide: every sentence it writes is marked with what it rests on. Shown by the run: the "
                   "traced run shows it. Counted from the run: this page counted it, and no model produced the number. Read: "
                   "it is in the spec or the code, at the place cited. Told: someone said it, and nothing here checks it. "
                   "Guessed: the guide's own inference. Does not know: the guide says it does not know. The guide sets the "
                   "order inside each group and cannot remove anything.")
    asked = [r for r in page["rows"] if r["group"] == "asked"]
    out.append("## Where to look\n\nEach thing the spec asks for is set against a real traced run of the code. The sorting "
               f"below is computed from the run, with no model. {len(asked)} things the spec asks for; "
               f"{sum(1 for r in asked if r['status'] != 'notrun')} of them have a run to show; "
               f"{sum(1 for r in asked if r['status'] == 'notrun')} were run by nothing; "
               f"{sum(1 for r in page['rows'] if r['group'] != 'asked')} things the change does that the spec does not ask "
               f"for; {len(page['unrun'])} changed places no run reaches. Tests whose result the change did not move: "
               f"{json.dumps(page['unchanged'])}.")
    n = 0
    for k, name in enumerate(KINDS):
        mine = [i for i in ids if kind_of(rows.get(i)) == k]
        if not mine:
            continue
        out.append(f"# {name} ({len(mine)})")
        for i in mine:
            n += 1
            r = rows.get(i)
            if r is None:
                body = [f"## {n}. Changed, and reached by no run\n\nThe change edits {len(page['unrun'])} places that no test "
                        "goes through. Nothing that ran says anything about them."]
                body += [f"- {u['what']}: {u['check']}" for u in page["unrun"]]
            else:
                body = [f"## {n}. {r['says']}\n\n[{STATUS[r['status']]}] "
                        + ("The spec asks for this." if r["group"] == "asked" else "The spec does not ask for this.")]
                if r.get("note"):
                    body.append(f"Note: {r['note']}")
                if r["status"] == "notrun":
                    body.append(f"{r.get('why') or ''}\n\nThere is no run to show and no code to point at. Nothing that ran "
                                "tells you whether this is true. Passing tests do not cover it.")
                for j, u in enumerate(r["runs"]):
                    t = u["test"]
                    body.append(f"Run {j + 1}: {u['name']} ({t['label']}; before the change: {t['before']}, after: {t['after']})\n"
                                f"Tried: {u.get('tried') or u.get('given')}\nHappened: {u.get('happened') or u.get('after')}")
                    if j < 3:  # the calls one step below, for the first runs of a place
                        calls = (u.get("calls") or {}).get("shown") or []
                        body.append("The calls in this run:\n" + "\n".join(call_line(c) for c in calls[:40])
                                    + (f"\n... and {len(calls) - 40} more" if len(calls) > 40 else ""))
            if i in stop:
                s = stop[i]
                body.append("The guide:\n" + "\n".join(f"- {label}: {said(s[key])}" for key, label in (
                    ("doing", "What this does"), ("why", "Why it matters"), ("look", "Where to look"),
                    ("risk", "What could go wrong"), ("yours", "What is yours to decide"))))
            out.append("\n\n".join(body))
    return "\n\n".join(out) + "\n"


def prompt(version: str, group: str) -> str:
    commit, story = VERSIONS[version]
    if group == "A":
        given = pull_request() + f"\n# The diff\n\n```diff\n{diff(commit)}```\n"
    else:
        given = countersign(story, with_guide=group == "B")
    return f"{given}\n---\n\n{INSTRUCTION}"


def cells():
    for version, n in READERS.items():
        for group in GROUPS:
            for k in range(1, n + 1):
                yield version, group, k


def main(argv: list[str]) -> int:
    what = argv[0] if argv else "prompts"
    out, results = HERE / "prompts", HERE / "results"
    if what == "prompts":
        out.mkdir(exist_ok=True)
        for version in VERSIONS:
            for group in GROUPS:
                try:
                    text = prompt(version, group)
                except (FileNotFoundError, SystemExit) as e:
                    print(f"{version} {group}: not ready ({str(e).splitlines()[0][:90]})")
                    continue
                (out / f"{version}-{group}.md").write_text(text)
                print(f"{version} {group}: {len(text):>8,} characters, about {len(text) // 4:>7,} tokens, "
                      f"sha256 {hashlib.sha256(text.encode()).hexdigest()[:12]}")
        return 0
    if what == "run":
        import llm
        os.environ["CODESTORY_MODEL"] = READER_MODEL
        limit = int(argv[argv.index("--limit") + 1]) if "--limit" in argv else None
        results.mkdir(exist_ok=True)
        done = 0
        for version, group, k in cells():
            path = results / f"{version}-{group}-{k:02d}.json"
            if path.exists():
                continue
            if limit is not None and done >= limit:
                break
            text = prompt(version, group)
            reply = llm.ask(SYSTEM, [{"role": "user", "content": text}], schema=SCHEMA, max_tokens=2000)
            answer = json.loads(llm.strip_fence(reply.text))
            path.write_text(json.dumps({"version": version, "group": group, "reader": k, "model": reply.model,
                                        "prompt_sha256": hashlib.sha256(text.encode()).hexdigest(), "decision": answer["decision"],
                                        "reason": answer["reason"], "cost": getattr(reply, "cost", None)}, indent=1))
            done += 1
            print(f"{version} {group} {k:02d}: {answer['decision']}", flush=True)
        return 0
    if what == "tally":
        rows = [json.loads(p.read_text()) for p in sorted(results.glob("*.json"))]
        for version in VERSIONS:
            for group in GROUPS:
                mine = [r for r in rows if r["version"] == version and r["group"] == group]
                print(f"{version:9} {group}  approve {sum(r['decision'] == 'approve' for r in mine):2}  "
                      f"withhold {sum(r['decision'] == 'withhold' for r in mine):2}  of {len(mine)}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
