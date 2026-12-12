"""A small made-up change story for the tests of the approval page (codestory/approve.py, guide.py, approve_host.py).

The story is of an invented pull request at Acme: `price()` gains a discount. Nothing here is a real person,
company or repository. The files are the ones approve.py reads: index.html (the data render.py embeds),
diff.tree.json (the traced runs), changes.json and spec.json, and the outline.json guide.py reads.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "codestory"))

BASE, HEAD = "b" * 40, "h" * 40
SOURCE = "def price(amount, code=None):\n    if code == 'ACME10':\n        return amount * 0.9\n    return amount\n\n\ndef label(x):\n    return str(x)\n"
T_DISCOUNT = "tests/test_shop.py::test_a_code_takes_ten_percent_off"
T_NO_CODE = "tests/test_shop.py::test_no_code_leaves_the_price_alone"
T_LABEL = "tests/test_shop.py::test_label_is_text"
T_SAME = "tests/test_shop.py::test_nothing_changed_here"


def call(fn, args, returned, line, calls=(), before=None):
    node = {"fn": fn, "file": "shop.py", "line": line, "args": args, "returned": returned, "calls": list(calls)}
    if before:
        node["before"] = {"outcome": before}
    return node


def tree(test, before, after, calls):
    return {"test": test, "before": before, "after": after, "tree": {"calls": calls}, "lines": {"head": {"shop.py": [1, 2, 3]}}}


def spec_lines():
    return [
        {"id": "s1", "says": "A code takes ten percent off.",
         "example": {"fn": "price", "args": {"amount": 100, "code": "ACME10"}, "expect": 90.0}},
        {"id": "s2", "says": "Without a code the price is unchanged.", "tests": ["test_no_code_leaves"]},
        {"id": "s3", "says": "An unknown code is refused.", "why_not_run": "No test tries an unknown code."},
        {"id": "s4", "says": "Half price for staff.",
         "example": {"fn": "price", "args": {"amount": 100, "code": "STAFF"}, "expect": 50.0}},
        {"id": "s5", "says": "Refunds are logged.", "tests": ["test_refund_is_logged"]},
    ]


@pytest.fixture
def story(tmp_path):
    data = {
        "title": "A discount code for Acme's shop", "number": 7,
        "repo": {"name": "acme/shop", "url": "https://example.com/acme/shop", "commit": HEAD, "base": BASE, "head": HEAD},
        "chapters": [{"n": 1, "title": "The code arrives", "md": "..."}, {"n": 2, "title": "A label, by the way", "md": "..."}],
        "flow": [{"kind": "test", "label": T_DISCOUNT, "chapter": 1},
                 {"kind": "call", "file": "shop.py", "fn": "price", "rev": HEAD, "chapter": 1},
                 {"kind": "test", "label": T_NO_CODE, "chapter": 1},
                 {"kind": "test", "label": T_LABEL, "chapter": 2},
                 {"kind": "call", "file": "shop.py", "fn": "label", "rev": HEAD, "chapter": 2}],
        "files": {f"{HEAD}:shop.py": SOURCE, f"{BASE}:shop.py": "def price(amount):\n    return amount\n"},
        "changed": {"shop.py": {"base": [1], "head": [1, 2, 3]}},
        "tests": [{"test": T_DISCOUNT, "before": "fail", "after": "pass"}, {"test": T_NO_CODE, "before": "fail", "after": "pass"},
                  {"test": T_LABEL, "before": "fail", "after": "pass"}, {"test": T_SAME, "before": "pass", "after": "pass"}],
        "unexercised": [{"function": "refund (outside functions)", "check": "no test reaches it"}],
    }
    (tmp_path / "index.html").write_text(
        '<html><head><meta charset="utf-8"></head><body><script type="application/json" id="data">'
        + json.dumps(data).replace("</", "<\\/") + "</script></body></html>")
    trees = [
        tree(T_DISCOUNT, "fail", "pass", [call("price", {"amount": "100", "code": '"ACME10"'}, "90.0", 1, before="→ 100")]),
        tree(T_NO_CODE, "fail", "pass", [call("price", {"amount": "100", "code": "null"}, "100", 1)]),
        tree(T_LABEL, "fail", "pass", [call("label", {"x": "3"}, '"3"', 7)]),
        tree(T_SAME, "pass", "pass", [call("label", {"x": "4"}, '"4"', 7)]),
    ]
    (tmp_path / "diff.tree.json").write_text(json.dumps(trees))
    (tmp_path / "changes.json").write_text(json.dumps({"files": {"shop.py": {"functions": [
        {"name": "price", "base": [1, 2], "head": [1, 4]}, {"name": "label", "head": [7, 8]}]}}}))
    (tmp_path / "spec.json").write_text(json.dumps({
        "source": {"kind": "issue", "title": "Issue 6: a discount code", "path": "docs/spec.md"}, "asked": "Add a discount code.",
        "lines_written_by": "a person", "lines": spec_lines()}))
    (tmp_path / "outline.json").write_text(json.dumps({"title": data["title"], "chapters": [
        {"title": "The code arrives", "facts": ["price() takes ten percent off for ACME10"]}]}))
    return tmp_path
