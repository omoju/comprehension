# Countersign turned on its own change: findings

A running notebook. Started Sat 12 Dec 2026, 12:13, at Omoju's direction: "the things that we're finding about just turning the product on itself, let's pull them together in a notebook because that will be part of our findings."

Kept by Claude, the AI assistant Omoju is building this with. Omoju's words are quoted and marked. Each entry says what was seen, how it was checked, and what is still not known. New entries go at the bottom, dated.

**The change under review:** everything added to this repository for Countersign, from commit `5aa99d5` (main) to `256c7c3` (branch `approval-page`): 23 files, 42 changed functions in 6 Python files. Claude wrote the code. Omoju asked for it and had not read it.

---

## 1. Why this was done at all

Omoju set out to read the new code by hand before it goes public, and stopped part-way through the first file.

> "Reading this by hand is very, very painful, and I'd rather read a code story or a change story, because this just feels like, after we're working on code story and countersign, it feels like I'm going backwards in time, and it's too painful, and I don't want to do it, and I'm not motivated to do it." (Omoju, 12 December 2026)

Before that, Omoju's question: "Could we actually use countersign to navigate through this code base faster, or a code story or something?"

## 2. The product could not be pointed at its own code, because nothing ran that code

Countersign stands on a traced run of tests. The Python code written for it this week had no tests. The server for the hosted guide had five, run by Node; the Python code had none.

- **Checked by:** listing the repository; there was no `tests` folder.
- **A correction:** Claude first said the new code had no tests at all. That was wrong for the server.
- **What it shows:** a product whose claim is "show me the run" was itself built without a recorded run. The product's own first question, what ran this, is what exposed it.

## 3. Tests were written so that there would be a run

47 tests in `tests/`, on a small made-up change. Their names are plain statements of what the code must do.

- **Checked by:** all 47 pass. The code was then broken on purpose in six places, one at a time (for example, an unproven spec line made to show as "ran"); each break failed at least one test; the code was restored and compared.
- **Not covered by any test:** the page's own JavaScript (the three views, the lock on the decision), the local server `approve_serve.py`, the reader script `experiment3/readers.py`, and `deeper()` in `approve.py`.
- **A limit to state plainly:** the same author wrote the code and the tests, in that order. Tests written afterwards describe what the code does. They cannot show it is what was wanted. That part is the spec's job and the reader's.

## 4. The story builder picked the wrong test files

Left to choose for itself, `review.py` took every changed test file in the package, including the server's two Node test files, and gave them to the Python test runner.

- **Checked by:** the first line of the build's log listed `check.test.mjs` and `worker.test.mjs` among the files for pytest.
- **Worked around by** naming the three Python test files. **Not fixed.**

## 5. The tracer counted tests more than once (a fault in CodeStories, older than this week)

With the Python runner and more than one test file, each file's tests were counted again for every later file. The tracer's output file was appended to by one step and merged again by the next.

- **How it was noticed:** 47 tests had been written, and the trace reported 87.
- **Checked by:** counting distinct test names in each story's record.

| Story | Tests listed | Distinct tests |
|---|---|---|
| This change, before the fix | 87 | 47 |
| pallets/werkzeug pull request 3308 | 710 | 278 |
| An earlier private story | 63 | 52 |

- **Fixed** with one line in `codestory/diff.py` (clear the file before each test file's run). After the fix this change traces as 47 tests, 47 distinct. The fix was committed later, in `d94cb2d`.
- **What it touched on the Werkzeug page:** the count of tests in the change (710 shown, 278 true) and the count of tests the change did not move (493 shown, 227 true). Each test's row was shown once, so the rows were not affected.
- **What it touched in experiment 3:** the text given to the Countersign groups of readers carried the inflated counts. Not rebuilt; recorded here.
- **What it did not touch:** the number appears nowhere in the pre-registration. Checked by search.
- **Why it matters:** three days of use on other people's code did not show this. The first run on a change whose test count the author knew by heart did.

## 6. Two tests show as passing before the change, on a file that did not exist before

The two tests of `diff_focus.py` are recorded as "pass" before and after, though that file is new.

- **Cause: not confirmed.** Likely: when the repository being traced is this one, the tracer's own folder is on the import path, so the old version borrows the new file.
- **Effect:** the page will count these two among tests the change did not move. That is wrong for them.
- **Not fixed.**

## 7. What the run reaches

The traced tests reach 25 of the 42 changed functions. Not reached: `deeper`; the local server's three handlers; `focus` and `main` in `diff_focus.py`; `pull_request` and `main` in `guide.py`; all nine functions of the reader script.

- **What it shows:** the page will carry these as changed and reached by no run. Nothing recorded shows them working. Claude ran them by hand during the week.

## 8. The spec

17 lines, assembled by Claude from Omoju's dictated requests of 9 to 12 December, most with Omoju's words attached. 10 are tied to tests. 7 are marked as run by nothing: the three views, the blocked decision, the order of the groups, the way to go deeper, the first screen, the live guide's two servers, and the reader experiment.

- **A limit to state plainly:** the person who asked did not write these lines. Whether a line misstates what was asked is for Omoju to judge on the page.

## 9. Cost: the story could not be finished inside the limit

Omoju approved up to $10 for the story, page and guide. Claude estimated under $10 from an earlier story of similar size, whose chapters cost $0.39 to $0.73 each. That estimate was wrong by a wide margin.

| Step | Cost |
|---|---|
| A first plan, stopped by Claude when the wrong test count was seen | not recorded; at most about $3.40 if it was billed |
| The plan of the story (6 chapters) | $3.41 |
| Chapter 1 of 6 | $3.47 |
| Chapters 2 to 6, the guide | not written; the build was stopped by Claude at the limit (Sat 12 Dec 2026, 12:14) |

Known spend $6.88; with the stopped first plan, possibly about $10.30.

- **Why each step cost so much:** every step gave the model about 400,000 tokens. The text of the traced runs for this change is 412,000 characters over 1,648 lines, because the functions under test take the whole page as an argument, and the trace records every argument in full. Tracing code whose inputs are large documents makes a large trace.
- **A second cause:** each step paid to load that text afresh. Nothing was reused between steps when run through the Claude sign-in.
- **What it shows:** the cost of a story follows the size of what the traced functions are handed, not the size of the change. The tracer has no cap on the size of a recorded argument. **Not fixed.**

- **Omoju, 12 December 2026, on reading this entry:** "this is exactly what I thought and what I wanted to focus on in the future to figure how to make it cheaper. And right now, I haven't done that work". So this is a known open problem, expected by Omoju before this run and now measured once: about 400,000 tokens a step for a change of 42 functions.
- **Where the cost could come down (Claude's notes; none tried):** record an argument's shape and size past a limit, and keep its full value in the trace file for the page; reuse the loaded text between steps, which the direct API allows and this run through the sign-in did not; give each chapter only its own span of the trace.

## 10. What could be built with no model at all

The approval page needs no model, so it was built from the trace and the spec as they stood: 17 things asked for, 10 with a run to show, 7 run by nothing, 3 things the change does that no line asks for, 15 changed places no run reaches; 24 screens. It has no guide. The full story it links to has its plan and its first chapter; chapters 2 to 6 are planned and not written.

- **Checked by:** opening the page in a browser; it draws with no errors.
- **What it shows:** the part of the product that costs nothing still gives the map of the change and every run. The parts that cost money are the prose and the guide.

## 11. Omoju's first reaction to the page and the one written chapter

> "Even so far, this is good." (Omoju, 12 December 2026, after opening the approval page and the story with one chapter of six written, before stepping out. Not yet a full read.)

## 12. The guide's own check caught the stale number

After the tracer was fixed, the repeated entries were removed from a copy of the Werkzeug record and the page was rebuilt (Sat 12 Dec 2026, 12:24). The rows came out identical. The count of tests the change did not move fell from 493 to 227. The page then refused to build with its written guide:

    stop x8.why[0]: ground "count" cites 'unchanged_tests', which is 227, and the sentence does not say 227

The guide's sentence said "493 of the 494 tests whose result the change did not move are passing", marked as counted from the run. With the count corrected, the sentence's ground no longer held, and the check stopped it from reaching the page.

- **What it shows:** the rule that a "counted" sentence must state the number the page computed did its job on a real error, one nobody had planted.
- **Also seen:** tracing Werkzeug again from scratch with the fixed tracer gives 278 tests, and the story's chapters, which were planned against the inflated trace, then group the runs differently (7 "not asked for" stops where there were 8). So a clean rebuild needs the story planned again, not only the counts corrected.
- **Done, Sat 12 Dec 2026, 12:32, with Omoju's approval:** the repeated entries were removed from the Werkzeug record and its two trace files, and the guide was written again by the model on the corrected counts ($1.27; 28 stops, no errors on the first attempt). The page now shows 278 tests. The story's chapters were not planned again.

## 13. The page named the wrong model for live answers

Found while rebuilding the Werkzeug page for hosting (Sat 12 Dec 2026, 12:32): the first screen said "The guide is live (claude-fable-5-2)". That is the model that wrote the guide in advance. Live answers on the hosted page come from another model, claude-opus-5-5, and the page had not asked the server anything: it said "live" whenever it had been given a server's address.

- **Fixed:** the page now asks the server whether the guide is there and which model answers, and says both: which model wrote the page's guide in advance, and which answers live. If the server does not answer, it says live questions are off.
- **Checked by:** opening the rebuilt page from a local address, which the hosted server refuses; the page said live questions are off. **Not yet checked** on the hosted address.

## 14. The first test of the hosted page: everything worked but the one thing that needs the server

After the pull request was merged and the site published (Sat 12 Dec 2026, 12:48), the hosted page was opened in a browser.

- **Worked:** the page loads with no errors, all 32 screens (the 28 stops, plus the start, the guide, where to look, and the decision); the story and the guide's public file are served; the page asks the server whether the guide is live and is told yes, with the model's name.
- **Did not work:** asking the guide a question. The browser refused to send it.
- **Cause:** before a question is sent, a browser first asks the server for permission. The server answered that request with an empty reply that it built wrongly, so the server failed and the browser got no permission. Checked by sending the same permission request by hand: the server returned an error.
- **Why it was not caught:** the server's five tests covered questions, refusals and who may ask. None sent the permission request. The local server never needs one, because page and server share an address there. So the fault could only show on the hosted address, and that had not been tested until the page was published.
- **Fixed in the code**, with a sixth test that fails without the fix and passes with it.
- **Deployed by Omoju and tested again, Sat 12 Dec 2026, 12:51.** The permission request now gets its answer. A question typed at the first stop on the hosted page ("Which line passes the conditional argument to send_file, and what value does it get by default?") came back in under half a minute, in four sentences, each marked: one Read, two Told, one Does not know. The guide said the page does not give the exact line, gave the range of lines it had read, repeated what the page's note says about the default, and said that no run confirms it. No errors in the browser.
- **What it shows:** "built, not tested" was the honest label for the hosted guide in the pre-registration, and it mattered. No model was called by the failed attempt and nothing was spent.

---

## Still to add as they happen

- What Omoju sees on the page, and which stops Omoju does not agree with.
- Whether the guide's account of this code holds up.
- Whether reading it this way was faster or better than reading by hand, in Omoju's judgment.
