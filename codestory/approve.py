"""A change story and the spec that asked for the change in; the page for the person asked to approve out.

    .venv/bin/python codestory/approve.py stories/<story> [--open]

Reads the story's rendered data (index.html, written by render.py) and its traced run (diff.tree.json), and
`spec.json` beside them: what was asked, line by line. A line names its evidence in one of two ways: an `example`
(a call, its arguments, what the spec expects back), which is looked up in the trace and compared; or `tests`
(parts of test names), whose traced runs are shown. A line with neither was run by nothing. No model is involved.
Everything is then sorted under the spec:

    asked, and a run shows it       asked, and the run differs      asked, and nothing ran it
    done by the change, asked by no line of the spec                changed, and reached by no run
    tests whose result did not change (a count)

Writes stories/<story>/approve.html: one screen at a time, the runs in front, the full story one link away. When
guide.py has written guide.json beside the story, the page carries the guide: where to look first and why, every
sentence marked with what it rests on. The guide orders the list; it cannot take anything off it.
"""

from __future__ import annotations

import html
import json
import re
import sys
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent


def story_data(story: Path) -> dict:
    """The data render.py embedded in the story's page: chapters, the map of the run, both sides of the code."""
    page = (story / "index.html").read_text()
    start = page.index('<script type="application/json" id="data">') + len('<script type="application/json" id="data">')
    return json.JSONDecoder().raw_decode(page[start:].lstrip().replace("<\\/", "</"))[0]


def quoted(value) -> str:
    return json.dumps(value)


def plain_name(test: str) -> str:
    """`tests/test_x.py::test_a_dry_run_sends_nothing` → `A dry run sends nothing`."""
    name = test.split("::")[-1].removeprefix("test_").replace("_", " ")
    return name[:1].upper() + name[1:]


def find_call(trees: list[dict], example: dict):
    """The first test whose run makes the spec's example call, and that call."""
    want = {k: quoted(v) for k, v in example["args"].items()}
    for t in trees:
        stack = list(t["tree"]["calls"])
        while stack:
            n = stack.pop(0)
            if n["fn"] == example["fn"] and all(n["args"].get(k) == v for k, v in want.items()):
                return t, n
            stack += n["calls"]
    return None, None


def before_of(node: dict) -> str:
    """What the same call gave before the change: the trace keeps it only where it differs."""
    b = (node.get("before") or {}).get("outcome")
    return b.removeprefix("→ ") if b else node.get("returned", "")


def flow_of(flow: list[dict], label: str) -> list[dict]:
    """The map of one test's run (its first telling, when the map tells a test twice)."""
    out, on, done = [], False, False
    for it in flow:
        if it["kind"] == "test":
            if on:
                done = True
            on = it["label"] == label and not done
        elif on:
            out.append({k: v for k, v in it.items() if k not in ("rev", "chapter")})
    return out


def base_code(data: dict, changes: dict, fn: str) -> dict | None:
    """The function as it stood before the change, where it existed."""
    for path, c in changes["files"].items():
        for f in c["functions"]:
            if f["name"] == fn and f.get("base"):
                src = data["files"].get(f"{data['repo']['base']}:{path}", "").splitlines()
                return {"file": path, "fn": fn, "start": f["base"][0], "lines": src[f["base"][0] - 1:f["base"][1]],
                        "changed": data["changed"].get(path, {}).get("base", [])}
    return None


def page_data(story: Path) -> dict:
    """Everything the page shows, computed from the run and the spec. No model is involved in any of it."""
    data = story_data(story)
    trees = json.loads((story / "diff.tree.json").read_text())
    changes = json.loads((story / "changes.json").read_text())
    spec = json.loads((story / "spec.json").read_text())
    repo = data["repo"]
    chapters = {c["n"]: {"title": c["title"], "md": c["md"]} for c in data["chapters"]}
    chapter_of = {}
    for it in data["flow"]:
        if it["kind"] == "test":
            chapter_of.setdefault(it["label"], it["chapter"])
    first = {}
    for t in trees:
        first.setdefault(t["test"], t)

    def calls_of(tree, depth_cap=3, cap=40):
        """The calls of one traced run, outermost first: what went in and what came back. Straight from the trace."""
        out, total = [], 0

        def walk(node, depth):
            nonlocal total
            for k in node.get("calls", []):
                if "<" in k["fn"]:  # generator and comprehension frames: steps inside a call, not calls
                    continue
                total += 1
                if depth <= depth_cap and len(out) < cap:
                    out.append({"fn": k["fn"], "file": k.get("file"), "line": k.get("line"), "depth": depth,
                                "args": k.get("args") or {}, "returned": k.get("returned", "")})
                walk(k, depth + 1)

        walk(tree, 1)
        return {"shown": out, "total": total}

    def run_of(t, n=None, given=None, expect=None):
        n = n or (t["tree"]["calls"][0] if t["tree"]["calls"] else None)
        lines = (t.get("lines") or {}).get("head") or t["tree"].get("lines") or {}
        told = next((v for part, v in spec.get("runs", {}).items() if part in t["test"]), {})
        return {"name": plain_name(t["test"]), "tried": told.get("tried"), "happened": told.get("happened"), "given": given, "args": n["args"] if n else {}, "fn": n["fn"] if n else None,
                "before": before_of(n) if n else "", "after": n.get("returned", "") if n else "",
                "expect": quoted(expect) if expect is not None else None,
                "test": {"label": t["test"], "before": t["before"], "after": t["after"]},
                "ran": {f: sorted(set(ls)) for f, ls in lines.items()}, "flow": flow_of(data["flow"], t["test"]),
                "calls": calls_of(t["tree"])}

    rows, claimed = [], set()
    for line in spec["lines"]:
        row = {"id": line["id"], "group": "asked", "says": line["says"], "runs": [], "base": None, "chapter": None,
               "note": line.get("note")}
        if line.get("example"):
            t, n = find_call(trees, line["example"])
            if t is None:
                row |= {"status": "notrun", "why": "The spec gives this example, and no run makes this call."}
            else:
                run = run_of(t, n, line.get("given"), line["example"]["expect"])
                row |= {"status": "matches" if run["after"] == run["expect"] else "differs", "runs": [run],
                        "base": base_code(data, changes, n["fn"]), "chapter": chapter_of.get(t["test"])}
                claimed.add(t["test"])
        elif line.get("tests"):
            found = [t for part in line["tests"] for name, t in first.items() if part in name]
            if not found:
                row |= {"status": "notrun", "why": "The tests named for this line are not in the run."}
            else:
                row |= {"status": "ran" if all(t["after"] == "pass" for t in found) else "differs",
                        "runs": [run_of(t) for t in found], "chapter": chapter_of.get(found[0]["test"])}
                claimed |= {t["test"] for t in found}
        else:
            row |= {"status": "notrun", "why": line.get("why_not_run", "The spec gives no example to run.")}
        rows.append(row)

    # Done by the change and asked by no line of the spec: tests whose result changed, that no line claims,
    # gathered under the chapter of the story that tells them.
    example_fns = {r["runs"][0]["fn"]: r for r in rows if r["runs"] and r["runs"][0]["expect"] is not None}
    # A story's chapter titles are written to be read as a story. A stop's title is a plain statement, like a line
    # of the spec, so a story may give one per chapter in spec.json under "unasked_titles".
    plain_titles = spec.get("unasked_titles") or {}
    extra: dict[int, dict] = {}
    for name, t in first.items():
        if t["before"] == t["after"] or name in claimed:
            continue
        n = t["tree"]["calls"][0] if t["tree"]["calls"] else None
        if n and n["fn"] in example_fns:
            example_fns[n["fn"]]["runs"].append(run_of(t, n))  # the same behaviour, another input
            continue
        ch = chapter_of.get(name)
        row = extra.setdefault(ch, {"id": f"x{ch}", "group": "extra", "status": "extra", "runs": [], "chapter": ch,
                                    "says": plain_titles.get(str(ch)) or chapters.get(ch, {}).get("title", "A change no chapter tells"), "note": None,
                                    "base": base_code(data, changes, n["fn"]) if n else None})
        row["runs"].append(run_of(t, n))
    rows += [extra[k] for k in sorted(extra, key=lambda k: (k is None, k))]

    files = {}
    for r in rows:
        for u in r["runs"]:
            for it in u["flow"]:
                src = data["files"].get(f"{repo['head']}:{it['file']}")
                if src is not None:
                    files.setdefault(it["file"], src.splitlines())
    same = [t for t in data["tests"] if t["before"] == t["after"]]
    link = f"{repo['url']}/blob/{repo['base']}/{spec['source']['path']}" if spec["source"].get("path") else None
    page = {"title": changes.get("title") or data["title"], "number": data.get("number"), "repo": repo,
            "pr": f"{repo['url']}/pull/{data['number']}" if data.get("number") else repo["url"],
            "spec": {"source": {"url": link, **spec["source"]}, "asked": spec["asked"],
                     "lines_written_by": spec["lines_written_by"], "runs_written_by": spec.get("runs_written_by"),
                     "caveat": spec.get("caveat")},
            "rows": rows, "chapters": chapters, "files": files,
            "changed": {p: c.get("head", []) for p, c in data["changed"].items() if p in files},
            "unrun": [{"what": re.sub(r"\s*\(outside functions\)", ", outside any function", u["function"]),
                       "check": u["check"]} for u in data.get("unexercised", [])],
            "unchanged": {"count": len(same), "passing": sum(t["after"] == "pass" for t in same)},
            "tests": [{"label": t["test"], "name": plain_name(t["test"]), "before": t["before"], "after": t["after"]}
                      for t in data["tests"]],
            "size": {"files": len(changes["files"]),
                     "functions": sum(len(c["functions"]) for c in changes["files"].values()),
                     "tests": len(data["tests"])}}
    return page


def build(story: Path) -> str:
    page = page_data(story)
    page["guide"] = None
    if (story / "guide.json").exists():  # written by guide.py; nothing it says reaches the page unchecked
        import guide as guiding
        found = json.loads((story / "guide.json").read_text())
        errors = guiding.check(found, page, guiding.context(story, page))
        if errors:
            sys.exit("guide.json does not pass its check; rerun guide.py:\n  " + "\n  ".join(errors))
        page["guide"] = found
    payload = json.dumps(page).replace("</", "<\\/")
    template = (HERE / "approve.template.html").read_text()
    return template.replace("__TITLE__", html.escape(page["title"])).replace("__DATA__", payload)


def deeper(story: Path) -> str:
    """The full change story as the approval page links to it: the same page, without the table of tests, the list
    of what no test reaches (the approval page has its own screen for that) and each chapter's proof line."""
    hide = ("<style>#evidence > div, .proofchip { display: none !important }</style>"
            # the chapters are drawn by script after load, so a link to #ch-N has nothing to land on yet: wait for it
            "<script>addEventListener('load', () => { const id = location.hash.slice(1); if (!id) return; let n = 0;"
            " const t = setInterval(() => { const e = document.getElementById(id);"
            " if (e) { e.scrollIntoView({ behavior: \"instant\" }); if (++n > 3) clearInterval(t); } else if (++n > 60) clearInterval(t); }, 150); });</script>")
    return (story / "index.html").read_text().replace("</head>", hide + "</head>", 1) if "</head>" in (story / "index.html").read_text() \
        else (story / "index.html").read_text().replace("<style>", hide + "<style>", 1)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    story = Path(args[0]).resolve()
    out = story / "approve.html"
    page = build(story)
    ask = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--ask-url=")), "")
    if ask:  # a hosted page: the guide lives at this address (countersign-worker/), not on the page's own server
        page = page.replace('<meta charset="utf-8">', f'<meta charset="utf-8"><meta name="guide-ask" content="{html.escape(ask)}">', 1)
    out.write_text(page)
    (story / "story.html").write_text(deeper(story))
    print(out)
    if "--open" in sys.argv:
        webbrowser.open(out.as_uri())
