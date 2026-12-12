"""A large change's trace is cut down by test function, not by dropping tests (codestory/diff_focus.py)."""
import diff_focus


def test_the_cases_of_a_parametrized_test_share_one_family():
    assert diff_focus.family("tests/x.py::test_a[case1]") == "tests/x.py::test_a"
    assert diff_focus.family("tests/x.py::test_a") == "tests/x.py::test_a"


def test_a_test_counts_as_moved_when_its_result_changed_or_it_does_not_pass():
    assert diff_focus.moved({"before": "fail", "after": "pass"})
    assert diff_focus.moved({"before": "fail", "after": "fail"})
    assert not diff_focus.moved({"before": "pass", "after": "pass"})
