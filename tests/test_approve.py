"""The approval page's rows are computed from the spec and the traced run, with no model (codestory/approve.py)."""
import json

import approve
import pytest
from conftest import T_DISCOUNT, T_LABEL


def rows(story):
    return {r["id"]: r for r in approve.page_data(story)["rows"]}


def test_a_spec_example_the_run_matches_is_marked_matches(story):
    row = rows(story)["s1"]
    assert row["status"] == "matches"
    assert row["runs"][0]["after"] == row["runs"][0]["expect"] == "90.0"


def test_a_spec_example_the_run_contradicts_is_marked_differs(story):
    spec = json.loads((story / "spec.json").read_text())
    spec["lines"][0]["example"]["expect"] = 80.0
    (story / "spec.json").write_text(json.dumps(spec))
    assert rows(story)["s1"]["status"] == "differs"


def test_a_spec_example_no_run_makes_is_marked_not_run(story):
    row = rows(story)["s4"]
    assert row["status"] == "notrun" and row["runs"] == []
    assert "no run makes this call" in row["why"]


def test_a_spec_line_naming_tests_that_ran_and_passed_is_marked_ran(story):
    row = rows(story)["s2"]
    assert row["status"] == "ran"
    assert row["runs"][0]["name"] == "No code leaves the price alone"


def test_a_spec_line_naming_a_failing_test_is_marked_differs(story):
    trees = json.loads((story / "diff.tree.json").read_text())
    trees[1]["after"] = "fail"
    (story / "diff.tree.json").write_text(json.dumps(trees))
    assert rows(story)["s2"]["status"] == "differs"


def test_a_spec_line_naming_tests_that_are_not_in_the_run_is_marked_not_run(story):
    row = rows(story)["s5"]
    assert row["status"] == "notrun"
    assert "not in the run" in row["why"]


def test_a_spec_line_with_no_evidence_is_marked_not_run_with_its_own_reason(story):
    row = rows(story)["s3"]
    assert row["status"] == "notrun"
    assert row["why"] == "No test tries an unknown code."


def test_every_spec_line_gets_a_row_and_none_is_dropped(story):
    assert [i for i in rows(story) if i.startswith("s")] == ["s1", "s2", "s3", "s4", "s5"]


def test_a_changed_test_no_spec_line_claims_becomes_a_not_asked_for_row(story):
    row = rows(story)["x2"]
    assert row["group"] == "extra" and row["says"] == "A label, by the way"
    assert [u["test"]["label"] for u in row["runs"]] == [T_LABEL]


def test_a_not_asked_for_row_takes_its_plain_title_from_the_spec_when_given(story):
    spec = json.loads((story / "spec.json").read_text())
    spec["unasked_titles"] = {"2": "Numbers are shown as text."}
    (story / "spec.json").write_text(json.dumps(spec))
    assert rows(story)["x2"]["says"] == "Numbers are shown as text."


def test_a_test_whose_result_did_not_change_is_counted_not_listed(story):
    page = approve.page_data(story)
    assert page["unchanged"] == {"count": 1, "passing": 1}
    assert all("test_nothing_changed_here" not in u["test"]["label"] for r in page["rows"] for u in r["runs"])


def test_changed_places_no_run_reaches_are_listed(story):
    assert approve.page_data(story)["unrun"] == [{"what": "refund, outside any function", "check": "no test reaches it"}]


def test_a_run_shows_what_the_call_gave_before_the_change(story):
    run = rows(story)["s1"]["runs"][0]
    assert run["before"] == "100" and run["after"] == "90.0"
    assert run["test"] == {"label": T_DISCOUNT, "before": "fail", "after": "pass"}


def test_a_run_lists_its_recorded_calls_with_arguments_and_results(story):
    calls = rows(story)["s1"]["runs"][0]["calls"]
    assert calls["total"] == 1
    assert calls["shown"][0] | {} == {"fn": "price", "file": "shop.py", "line": 1, "depth": 1,
                                      "args": {"amount": "100", "code": '"ACME10"'}, "returned": "90.0"}


def test_the_code_before_the_change_is_shown_where_the_function_existed(story):
    base = rows(story)["s1"]["base"]
    assert base["fn"] == "price" and base["lines"] == ["def price(amount):", "    return amount"]


def test_plain_name_turns_a_test_name_into_a_sentence():
    assert approve.plain_name("tests/test_x.py::test_a_dry_run_sends_nothing") == "A dry run sends nothing"


def test_the_size_of_the_change_is_counted(story):
    assert approve.page_data(story)["size"] == {"files": 1, "functions": 2, "tests": 4}


def test_the_built_page_carries_its_data_and_no_guide_when_none_is_written(story):
    html = approve.build(story)
    assert "__DATA__" not in html and "__TITLE__" not in html
    assert '"guide": null' in html and "A code takes ten percent off." in html


def test_a_written_guide_that_fails_its_check_stops_the_page_from_being_built(story):
    (story / "guide.json").write_text(json.dumps({"arrival": [], "stops": [], "questions": []}))
    with pytest.raises(SystemExit) as stop:
        approve.build(story)
    assert "does not pass its check" in str(stop.value)
