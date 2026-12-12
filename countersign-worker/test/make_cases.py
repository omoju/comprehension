"""Write test/cases.json: sentences, and what codestory/guide.py's check says of each. The JavaScript copy of the
check (src/check.js) must say the same. Run from the repository root:  python3 countersign-worker/test/make_cases.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "codestory"))
import guide  # noqa: E402

TESTS = ["test apply conditions", "test if match"]
FACTS = {"specs": ["s1", "s2"], "lengths": {"src/acme/anvil.py": 120}, "told": ["note", "description"],
         "counts": {"spec_not_run": 1, "unreached": 23, "unchanged_tests": 493}}
PAGE = {"rows": [{"id": "s1", "group": "asked", "status": "ran"}, {"id": "s2", "group": "asked", "status": "notrun"},
                 {"id": "x1", "group": "extra", "status": "extra"}],
        "unrun": [{}] * 23, "unchanged": {"count": 494, "passing": 493}}
CTX = {"lengths": FACTS["lengths"], "told": set(FACTS["told"])}
NONE = {"test": None, "spec": None, "file": None, "lines": None, "source": None}


def s(text, ground, **cite):
    return {"text": text, "ground": ground, "cite": {**NONE, **cite}}


SENTENCES = [
    s("It ran.", "run", test="test if match"),
    s("It ran, in a test that is not here.", "run", test="test something else"),
    s("It ran, with no test named.", "run"),
    s("The spec asks for it.", "read", spec="s1"),
    s("A spec line that does not exist.", "read", spec="s9"),
    s("A line of the change, not a spec line.", "read", spec="x1"),
    s("Lines of a changed file.", "read", file="src/acme/anvil.py", lines="10-20"),
    s("One line of a changed file.", "read", file="src/acme/anvil.py", lines="120-120"),
    s("Lines past the end.", "read", file="src/acme/anvil.py", lines="110-121"),
    s("Lines backwards.", "read", file="src/acme/anvil.py", lines="20-10"),
    s("Line zero.", "read", file="src/acme/anvil.py", lines="0-5"),
    s("Lines not written as a range.", "read", file="src/acme/anvil.py", lines="10"),
    s("Lines with words around them.", "read", file="src/acme/anvil.py", lines="lines 10-20"),
    s("A file that is not in the change.", "read", file="src/acme/rocket.py", lines="1-2"),
    s("A file named constructor.", "read", file="constructor", lines="1-1"),
    s("A file with no lines.", "read", file="src/acme/anvil.py"),
    s("Read, citing nothing.", "read"),
    s("The description says so.", "told", source="description"),
    s("A reviewer says so, and no review is here.", "told", source="review"),
    s("Told, by no one.", "told"),
    s("One of the two things asked is run by nothing.", "count", source="spec_not_run"),
    s("1 of the 2 things asked is run by nothing.", "count", source="spec_not_run"),
    s("Twenty-three changed places are reached by no run.", "count", source="unreached"),
    s("Twenty changed places are reached by no run.", "count", source="unreached"),
    s("Of 494 unchanged tests, 493 pass.", "count", source="unchanged_tests"),
    s("Of 494 unchanged tests, 4,930 pass.", "count", source="unchanged_tests"),
    s("Many changed places are reached by no run.", "count", source="unreached"),
    s("Three reviewers looked.", "count", source="reviewers"),
    s("A count with no key.", "count"),
    s("A plain guess.", "guess"),
    s("A guess that cites a test.", "guess", test="test if match"),
    s("Not known.", "unknown"),
    s("Not known, yet citing a spec line.", "unknown", spec="s1"),
    s("A ground that is not one.", "certain"),
    s("", "guess"),
    s("   ", "run", test="test if match"),
    {"text": "No cite at all.", "ground": "guess"},
    {"text": "A run with no cite at all.", "ground": "run"},
    {"text": "No ground."},
    "not a sentence",
]

cases = [{"sentence": x, "holds": not guide.sentence_errors(x, "", set(TESTS), PAGE, CTX)} for x in SENTENCES]
out = Path(__file__).with_name("cases.json")
out.write_text(json.dumps({"tests": TESTS, "facts": FACTS, "cases": cases}, indent=1) + "\n")
print(out, sum(c["holds"] for c in cases), "hold of", len(cases))
