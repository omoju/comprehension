"""Write what the hosted guide reads: <story>/ask.json, published beside approve.html.

    python3 codestory/approve_host.py stories/<story>

The hosted guide (countersign-worker/) holds no story of its own. It reads this one public file, so anyone can see
exactly what the model is given: the prompt, the page's computed content, each stop's own brief, and the facts a
cite is checked against. approve_serve.py builds the same things on each question; this writes them down once.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import guide as guiding
from approve import page_data

INSTRUCTION = ("calls_recorded_in_the_runs_at_this_stop holds the function calls the trace recorded for each run "
               "here: what went in, what came back, and the file and line. Quote a call exactly when asked for one, "
               "and mark it run with that test as its cite.")


def call_line(k: dict) -> str:
    return f'{k["fn"]}({", ".join(f"{a}={v}" for a, v in k["args"].items())}) -> {k["returned"]}  [{k["file"]}:{k["line"]}]'


def build(story: Path) -> dict:
    page = page_data(story)
    ctx = guiding.context(story, page)
    saved = story / "guide.json"
    written = json.loads(saved.read_text()) if saved.exists() else {}
    common = guiding.brief(story, page, ctx, {})
    common.pop("pull_request")
    common["how_this_got_here"] = written.get("arrival")
    stops = {}
    for stop in guiding.stop_ids(page):
        row = next((r for r in page["rows"] if r["id"] == stop), None)
        chapter = (page["chapters"].get(str(row["chapter"])) or page["chapters"].get(row["chapter"])) \
            if row and row.get("chapter") else None
        stops[stop] = {
            "tests": sorted({u["test"]["label"] for u in row["runs"]}) if row else [],
            "brief": {"this_stop": stop,
                      "guide_on_the_page_for_this_stop": next((s for s in written.get("stops", []) if s["id"] == stop), None),
                      "chapter_for_this_stop": chapter,
                      "calls_recorded_in_the_runs_at_this_stop": [
                          {"test": u["test"]["label"], "calls": [call_line(k) for k in u["calls"]["shown"]]}
                          for u in (row["runs"] if row else [])]}}
    return {"system": guiding.ASK_SYSTEM, "schema": guiding.ANSWER_SCHEMA, "instruction": INSTRUCTION, "page": common,
            "stops": stops,
            "check": {"specs": sorted(r["id"] for r in page["rows"] if r["group"] == "asked"),
                      "lengths": ctx["lengths"], "told": sorted(ctx["told"]),
                      "counts": {k: v["number"] for k, v in guiding.counts(page).items()}}}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = Path(sys.argv[1]).resolve() / "ask.json"
    out.write_text(json.dumps(build(out.parent), ensure_ascii=False) + "\n")
    print(out, f"{out.stat().st_size // 1024} KB")
