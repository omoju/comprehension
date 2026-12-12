"""Cut a large change's merged trace down to what one prompt can hold, without retracing.

    python3 codestory/diff_focus.py stories/<story>

diff.py traces every test in the change's test files and folds each run to fit DIFF_BUDGET lines. When there are
hundreds of tests that floor is still far too long (710 tests at 25 lines each is 21,000 lines). This rewrites
diff.txt from the same two traces (trace.base.json, trace.head.json), showing:

  - one run for each test function whose result the change moved (a parametrized test's first case stands for
    the rest, which are counted under it),
  - one line counting the tests that pass before and after.

Nothing is dropped from the record: diff.json still lists every test, coverage still comes from the full runs, and
diff.tree.json still holds every test's calls. Only the text the plan is written from gets shorter.
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import diff as D  # noqa: E402


def family(test: str) -> str:
    """A parametrized test's cases share a function: tests/x.py::test_a[case1] -> tests/x.py::test_a"""
    return re.sub(r"\[.*$", "", test)


def moved(t: dict) -> bool:
    return t["before"] != t["after"] or t["after"] != "pass"


def focus(base: dict, head: dict, changes: dict) -> tuple[list[str], dict, list[dict]]:
    touched = {(f["name"], path) for path, c in changes.items() for f in c["functions"]}
    _, summary, trees = D.compare(base, head, changes)  # every test, verdicts as diff.py gives them
    groups, order = defaultdict(list), []
    for t in trees:
        if moved(t):
            fam = family(t["test"])
            if fam not in groups:
                order.append(fam)
            groups[fam].append(t)
    lines = []
    for fam in order:
        cases = groups[fam]
        shown = cases[0]
        lines.append(f"## test: {shown['test']}   (before: {shown['before']}, after: {shown['after']})")
        if D.interesting(shown["tree"], touched):
            D.render(shown["tree"], touched, 0, lines)
        else:
            lines.append("  (no difference, touches nothing changed)")
        if len(cases) > 1:
            kinds = defaultdict(int)
            for c in cases[1:]:
                kinds[f"before {c['before']}, after {c['after']}"] += 1
            lines.append(f"  ({len(cases) - 1} more cases of this test are recorded and not shown here: "
                         + "; ".join(f"{n} {k}" for k, n in kinds.items()) + ")")
        lines.append("")
    still = sum(1 for t in trees if not moved(t))
    lines.append(f"## {still} other tests in these files pass before and after the change; their runs are recorded "
                 "and not shown here")
    return lines, summary, trees


def main(story: Path) -> int:
    changes = json.loads((story / "changes.json").read_text())["files"]
    base, head = (json.loads((story / f"trace.{s}.json").read_text()) for s in ("base", "head"))
    _, full, _ = D.compare(base, head, changes)
    coverage = full["coverage"]  # from the full runs: folding cuts deep calls, but they were still reached
    for per_test in (400, 250, 150, 100, 60, 40, 25):
        lines, summary, trees = focus(D.shrink(base, per_test), D.shrink(head, per_test), changes)
        if len(lines) <= D.DIFF_BUDGET:
            break
    summary["coverage"] = coverage
    (story / "diff.txt").write_text("\n".join(lines) + "\n")
    (story / "diff.tree.json").write_text(json.dumps(trees) + "\n")
    (story / "diff.json").write_text(json.dumps(summary, indent=1) + "\n")
    shown = sum(1 for line in lines if line.startswith("## test: "))
    print(f"diff.txt: {len(lines)} lines, {shown} runs shown at up to {per_test} lines each, "
          f"{len(trees)} tests recorded, {len(summary['proofs'])} fail before and pass after")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
