"""Serve an approval page with its guide live: the person can ask the guide a question at any stop.

    .venv/bin/python codestory/approve_serve.py stories/<story> [--port 8772]

Serves the story folder on localhost, so approve.html and story.html open as usual, and adds one thing:

    POST /ask  {"question": "...", "stop": "<row id or unrun>"}
      -> {"answer": [{text, ground, cite}, ...], "downgraded": n}

The answer comes from the model through llm.py, with the spec, what the run showed, the guide already on the page
and the chapter for that stop. It is written in the same sentences-with-grounds as the guide and goes through the
same check. A live answer cannot be sent back for repair, so a sentence whose "run" or "read" cite does not resolve
is shown as a guess, and the count of those comes back with it. GET /ask says the guide is live. Nothing is stored.
"""

from __future__ import annotations

import json
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import env  # noqa: F401
import guide as guiding
import llm
from approve import page_data


class Handler(SimpleHTTPRequestHandler):
    story: Path

    def send_json(self, code: int, body: dict) -> None:
        raw = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path.split("?")[0] in ("", "/"):  # the bare address opens the approval page, not the full story
            self.send_response(302)
            self.send_header("Location", "/approve.html")
            self.end_headers()
            return
        if self.path.split("?")[0].rstrip("/").endswith("/ask"):
            return self.send_json(200, {"live": True, "model": llm.describe()})
        if self.path.split("?")[0].endswith("/approve.html"):  # mark the page, so it knows it can ask
            raw = (self.story / "approve.html").read_bytes().replace(b"<meta charset=\"utf-8\">", b"<meta charset=\"utf-8\"><meta name=\"guide-live\" content=\"1\">", 1)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return self.wfile.write(raw)
        return super().do_GET()

    def do_POST(self):
        if not self.path.split("?")[0].rstrip("/").endswith("/ask"):
            return self.send_json(404, {"error": "There is nothing here to post to."})
        try:
            asked = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 20000)))
            question, stop = str(asked["question"]).strip()[:2000], str(asked["stop"])
        except (ValueError, KeyError, TypeError):
            return self.send_json(400, {"error": "Send a question and the stop it is about."})
        page = page_data(self.story)
        if not question or stop not in guiding.stop_ids(page):
            return self.send_json(400, {"error": "Send a question and the stop it is about."})
        ctx = guiding.context(self.story, page)
        row = next((r for r in page["rows"] if r["id"] == stop), None)
        saved = self.story / "guide.json"
        written = json.loads(saved.read_text()) if saved.exists() else {}
        brief = guiding.brief(self.story, page, ctx, {})
        brief.pop("pull_request")
        brief["guide_on_the_page_for_this_stop"] = next((s for s in written.get("stops", []) if s["id"] == stop), None)
        brief["how_this_got_here"] = written.get("arrival")
        brief["this_stop"] = stop
        brief["chapter_for_this_stop"] = page["chapters"].get(str(row["chapter"])) or page["chapters"].get(row["chapter"]) if row and row.get("chapter") else None
        brief["calls_recorded_in_the_runs_at_this_stop"] = [
            {"test": u["test"]["label"], "calls": [f'{k["fn"]}({", ".join(f"{a}={v}" for a, v in k["args"].items())}) -> {k["returned"]}  [{k["file"]}:{k["line"]}]'
                                                   for k in u["calls"]["shown"]]} for u in (row["runs"] if row else [])]
        content = json.dumps(brief, indent=1, ensure_ascii=False) + (f"\n\ncalls_recorded_in_the_runs_at_this_stop holds the function calls the trace recorded for each run here: what went in, "
                                                                       f"what came back, and the file and line. Quote a call exactly when asked for one, and mark it run with that test as its cite."
                                                                       f"\n\nThe person is at stop {stop!r} and asks:\n\n{question}")
        try:
            reply = llm.ask(guiding.ASK_SYSTEM, [{"role": "user", "content": content}], schema=guiding.ANSWER_SCHEMA,
                            max_tokens=3000, effort="low")
            answer = json.loads(reply.text)["answer"]
        except Exception as e:  # the page says the guide could not answer; it never makes an answer up
            print(f"ask failed: {type(e).__name__}: {str(e)[:300]}", file=sys.stderr)
            return self.send_json(502, {"error": f"The guide could not answer: the model call failed ({type(e).__name__})."})
        tests = {u["test"]["label"] for u in row["runs"]} if row else set()
        return self.send_json(200, {"answer": answer, "downgraded": guiding.soften(answer, tests, page, ctx), "model": reply.model})


if __name__ == "__main__":
    argv = sys.argv[1:]
    port = 8772
    if "--port" in argv:
        at = argv.index("--port")
        port = int(argv[at + 1])
        del argv[at:at + 2]
    if len(argv) != 1:
        sys.exit(__doc__)
    story = Path(argv[0]).resolve()
    Handler.story = story
    server = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(story)))
    print(f"http://localhost:{port}/approve.html   (the guide answers through {llm.describe()})")
    server.serve_forever()
