"""Nothing the guide says reaches the page unchecked: every sentence's ground must hold (codestory/guide.py)."""
import copy
import json

import approve
import approve_host
import guide
import pytest
from conftest import T_DISCOUNT, T_LABEL, T_NO_CODE

NO_CITE = {"test": None, "spec": None, "file": None, "lines": None, "source": None}


def s(text, ground, **cite):
    return {"text": text, "ground": ground, "cite": NO_CITE | cite}


@pytest.fixture
def page(story):
    return approve.page_data(story)


@pytest.fixture
def ctx(story, page):
    return guide.context(story, page, {"description": "Adds a discount.", "checks": "3 passed"})


def errors(sentence, page, ctx, tests=frozenset({T_DISCOUNT})):
    return guide.sentence_errors(sentence, "here", set(tests), page, ctx)


def test_shown_by_the_run_holds_when_it_cites_a_run_at_this_stop(page, ctx):
    assert errors(s("The run returns 90.", "run", test=T_DISCOUNT), page, ctx) == []


def test_shown_by_the_run_fails_when_it_cites_a_run_from_another_stop(page, ctx):
    assert "not a run on this stop" in errors(s("It returns text.", "run", test=T_LABEL), page, ctx)[0]


def test_shown_by_the_run_fails_at_a_stop_with_no_run(page, ctx):
    assert "this stop has no run" in errors(s("It works.", "run", test=T_DISCOUNT), page, ctx, tests=())[0]


def test_read_holds_for_a_line_of_the_spec(page, ctx):
    assert errors(s("The spec asks for ten percent.", "read", spec="s1"), page, ctx) == []


def test_read_fails_for_a_spec_line_that_does_not_exist(page, ctx):
    assert "cites spec line 's99'" in errors(s("The spec asks.", "read", spec="s99"), page, ctx)[0]


def test_read_holds_for_lines_inside_a_file_after_the_change(page, ctx):
    assert errors(s("The check is on line 2.", "read", file="shop.py", lines="2-3"), page, ctx) == []


def test_read_fails_for_lines_past_the_end_of_the_file(page, ctx):
    assert "not lines of a file" in errors(s("See there.", "read", file="shop.py", lines="2-300"), page, ctx)[0]


def test_read_fails_for_a_file_that_is_not_in_the_change(page, ctx):
    assert "not lines of a file" in errors(s("See there.", "read", file="other.py", lines="1-1"), page, ctx)[0]


def test_read_fails_with_nothing_cited(page, ctx):
    assert "needs cite.spec" in errors(s("I read it.", "read"), page, ctx)[0]


def test_counted_holds_when_the_sentence_states_the_number_the_page_counted(page, ctx):
    assert guide.counts(page)["spec_not_run"] == {"number": 3, "of": 5, "what": "things the spec asks for that no changed test runs"}
    assert errors(s("Three things the spec asks for were not run.", "count", source="spec_not_run"), page, ctx) == []
    assert errors(s("3 of 5 were not run.", "count", source="spec_not_run"), page, ctx) == []


def test_counted_fails_when_the_sentence_states_a_different_number(page, ctx):
    assert "does not say 3" in errors(s("Two things were not run.", "count", source="spec_not_run"), page, ctx)[0]


def test_counted_fails_for_a_count_the_page_does_not_keep(page, ctx):
    assert "the counts are" in errors(s("Nine files changed.", "count", source="files"), page, ctx)[0]


def test_told_holds_for_a_source_that_was_given(page, ctx):
    assert errors(s("The author says it adds a discount.", "told", source="description"), page, ctx) == []


def test_told_fails_for_a_source_that_was_not_given(page, ctx):
    assert "available here" in errors(s("A reviewer approved.", "told", source="review"), page, ctx)[0]


def test_a_guess_and_does_not_know_take_no_cite(page, ctx):
    assert errors(s("Probably fine.", "guess"), page, ctx) == []
    assert errors(s("I do not know.", "unknown"), page, ctx) == []
    assert "takes no cite" in errors(s("Probably fine.", "guess", spec="s1"), page, ctx)[0]


def test_a_sentence_with_no_ground_or_no_text_fails(page, ctx):
    assert errors(s("Trust me.", "certain"), page, ctx) == ["here: no ground"]
    assert errors(s("  ", "guess"), page, ctx) == ["here: an empty sentence"]


def test_a_live_answer_whose_ground_does_not_hold_becomes_a_guess(page, ctx):
    answer = [s("The run returns 90.", "run", test=T_DISCOUNT), s("It returns text.", "run", test=T_LABEL)]
    assert guide.soften(answer, {T_DISCOUNT}, page, ctx) == 1
    assert [a["ground"] for a in answer] == ["run", "guess"]
    assert answer[1]["cite"] == NO_CITE


def test_numbers_are_recognised_as_digits_or_words():
    assert guide.says_number("Twenty-one tests pass.", 21) and guide.says_number("1,012 passed", 1012)
    assert not guide.says_number("Thirteen tests pass.", 3)


def test_the_stops_are_every_row_and_the_unreached_places(page):
    assert guide.stop_ids(page) == ["s1", "s2", "s3", "s4", "s5", "x2", "unrun"]


def a_whole_guide(page):
    def stop(i):
        return {"id": i} | {part: [s("Probably.", "guess")] for part in guide.PARTS}
    return {"arrival": [s("Asked in the spec.", "read", spec="s1")] * 3,
            "stops": [stop(i) for i in guide.stop_ids(page)],
            "questions": [{"stop": "s1", "ask": "What comes back?", "answer": "90", "ground": "run",
                           "cite": NO_CITE | {"test": T_DISCOUNT}, "wrong": ["100", "80", "50"]}] * 3}


def test_a_whole_guide_that_covers_every_stop_once_passes(page, ctx):
    assert guide.check(a_whole_guide(page), page, ctx) == []


def test_a_guide_cannot_leave_a_stop_out(page, ctx):
    g = a_whole_guide(page)
    g["stops"] = [x for x in g["stops"] if x["id"] != "s3"]
    assert any("'s3' appears 0 times" in e for e in guide.check(g, page, ctx))


def test_a_guide_cannot_add_a_stop_that_is_not_on_the_page(page, ctx):
    g = a_whole_guide(page)
    g["stops"].append(copy.deepcopy(g["stops"][0]) | {"id": "s77"})
    assert any("'s77' is not on the page" in e for e in guide.check(g, page, ctx))


def test_a_question_must_rest_on_the_run_or_on_something_read(page, ctx):
    g = a_whole_guide(page)
    g["questions"][0] = g["questions"][0] | {"ground": "guess", "cite": NO_CITE}
    assert any("must rest on the run" in e for e in guide.check(g, page, ctx))


def test_the_hosted_guide_is_given_the_same_facts_the_check_uses(story, page):
    (story / "guide.json").write_text(json.dumps(a_whole_guide(page) | {"meta": {"told": ["description"]}}))
    ask = approve_host.build(story)
    assert ask["check"]["specs"] == ["s1", "s2", "s3", "s4", "s5"]
    assert ask["check"]["lengths"] == {"shop.py": 8}
    assert ask["check"]["counts"] == {"spec_not_run": 3, "unreached": 1, "unchanged_tests": 1}
    assert ask["stops"]["s2"]["tests"] == [T_NO_CODE]
    assert ask["stops"]["s1"]["brief"]["calls_recorded_in_the_runs_at_this_stop"][0]["calls"] == \
        ['price(amount=100, code="ACME10") -> 90.0  [shop.py:1]']


def test_the_model_is_given_the_pages_own_rows_and_counts(story, page, ctx):
    brief = guide.brief(story, page, ctx, {"description": "Adds a discount."})
    assert brief["stop_ids"] == guide.stop_ids(page)
    assert brief["counts"]["spec_not_run"]["number"] == 3
    assert brief["stops"][2] | {} == {"id": "s3", "group": "asked for in the spec", "status": "notrun",
                                      "says": "An unknown code is refused.", "why_not_run": "No test tries an unknown code.",
                                      "note_on_page": None, "runs": []}
    assert brief["chapters_of_the_story"] == [{"title": "The code arrives", "facts": ["price() takes ten percent off for ACME10"]}]


def test_the_storys_chapters_can_be_left_out_of_what_the_model_is_given(story, page, ctx, monkeypatch):
    monkeypatch.setenv("GUIDE_WITHOUT_STORY", "1")
    assert "chapters_of_the_story" not in guide.brief(story, page, ctx, {})
