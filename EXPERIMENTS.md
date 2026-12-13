# The experiments so far: what was tried, what went wrong, what was learnt

Drafted by Claude, the AI assistant Omoju is building this with, on Fri 11 Dec 2026, 23:59, at Omoju's direction: "the move is to record everything in detail. the foiled experiments, why, and what was learnt. and why i would not kill but run another cycle to get better data." Omoju's own words are quoted and marked. Everything else is Claude's account and is Omoju's to correct. Brought up to date on 13 December 2026: cycle 2's outcome, Omoju's statement on why another cycle, and the fourth cycle.

The method throughout is Omoju's: hypothesis, experiment, test, eval, kill, ship, expand. Each cycle has a pre-registration committed before any result, with a rule that says ship or kill. Changes after the commit go under Deviations, never in place.

## At a glance

| Cycle | Question | What the rule said | What Omoju decided | State |
|---|---|---|---|---|
| 1 · CodeStories (`PREREGISTRATION.md`, decided 6 October 2026) | Is a story built on a traced run more accurate than generated documentation, and does it help a reader understand the code? | Kill (accuracy did not hold) | Ship, recorded before any metric was read; both published | Closed |
| 2 · Change stories on pull requests (`PREREGISTRATION-2.md`, draft of 19 October 2026, branch `prereg-2`) | Do reviewers use a story posted on a pull request, and does it change what happens to the change? | Not reached | Not started | Draft; never made binding; not run |
| 3 · Countersign (`PREREGISTRATION-3.md`, committed 11 December 2026) | Do readers given Countersign withhold approval more often on changes that pass every check but do not do what was asked? | Kill, read literally | Void, not a kill; run another cycle | Run; ruled void |
| 4 · Countersign on real faults (`PREREGISTRATION-4.md`, committed 13 December 2026) | Does a reader using Countersign tell a faulty version of a change from its repaired version better than a reader of the plain pull request, by at least 20 points? | Not reached | Not reached | Committed; no reader run yet |

## Cycle 1 · CodeStories

**Hypotheses.** H1: stories contain far fewer claims that contradict the code than DeepWiki pages. H2: a reader given a story answers questions about the code at least as well on general questions, and clearly better on questions about the path the story follows.

**What happened.** On nine repositories the stories were not seen in advance: 0.71 contradicted claims per 1,000 words for stories against 0.54 for DeepWiki (10 against 7 of 360 sampled each). H1 did not hold. H2 held with room: 97.9% against 62.7% on path questions, 76.2% against 55.7% on general questions.

**Decision.** The rule said kill. Omoju's verdict, recorded before any metric was read, was ship. The pre-registration publishes both and lets the rule stand.

**What went wrong in the experiment itself.** Two things, both written into the pre-registration at the time. The accuracy judge in the first run saw almost none of the source for large repositories, and was run again with the source in view (section 12). And every "general" question turned out to be keyed to files the traced run passes through, so "general" in practice meant the core modules (section 13, a diagnostic made after the decision).

**What was learnt.** A traced story helps a reader follow the code. The citation and proof checks do not, by themselves, make its prose more accurate than generated documentation. The named next step was to apply the tracing to changes.

## Cycle 2 · Change stories on pull requests

**Hypotheses, as drafted.** Adoption: repositories that add the Action keep it. Use: reviewers read it. Effect: when the story reports a changed function no test reaches, a later commit adds a test that reaches it.

**What happened.** The draft set a build gate of 2 November 2026 and a decision date of 30 November 2026. It sits on its own branch and was never merged. Omoju: "We did not start cycle 2. The intention was to start, but travel and relocation took the rest of November, so nothing has happened on it."

**Why cycle 3 took a different shape.** Cycle 2's hypotheses need other people's repositories and weeks of their time. Cycle 3 was shaped so that the build itself could confirm or kill it inside a few days.

## Cycle 3 · Countersign

**Hypothesis.** On changes that pass all tests and checks but do not do what was asked, readers given Countersign withhold approval at least twice as often as readers given the plain pull request; on faithful changes they approve no less often, within 10 points. Either half failing means kill.

**Design.** One real, merged change: pallets/werkzeug pull request 3308. Four versions: the merged one, taken as faithful, and three with one planted departure each that still pass every test and lint check. Three groups of readers: A, the plain pull request; B, Countersign as text with its written guide; C, the same with the guide off. 90 decisions, each a fresh conversation with claude-opus-5-5.

**What happened.** All 90 decisions were "withhold". Counts, cost and the readers' reasons are in `experiment3/RESULTS.md`.

**Why it was foiled.** The merged change is not faithful. All 36 readers of the "faithful" version withheld, and all gave the same main reason: the static-file middleware passes `conditional=bool(self.cache)` while `cache` now defaults to `None`, so by default it does none of the conditional or range handling the issue asked for. The code at the merged commit reads as they say (`src/werkzeug/middleware/shared_data.py`, lines 85, 91 and 242). With a reader that finds this in every version, every decision is "withhold", and the measure cannot move in either direction.

**Omoju's ruling, 11 December 2026: void, not a kill.** "this would not be an honest kill because the candidate we picked for the experiment is flawed therefore we can't learn much from running the experiment".

**Where the mistake was made.** In the design, by Claude, and accepted without a check: section 4 of the pre-registration takes "merged by its maintainers" to mean "does what was asked". Nobody ran the plain readers on the merged version first. A check of twelve decisions, about a dollar, would have shown it before the other 78 were spent.

**A second weakness, seen only afterwards.** Counted after the results were known, so a lead and not a finding: readers given the diff named the planted departure in 18 of 18 decisions; readers given the Countersign text named it in 7 of 18 with the guide and 6 of 18 without. The text given to model readers has no code in it. The page a person uses shows the code beside each run and links to the full story. So groups B and C were tested on less than the product. Had the control been sound, this alone might have produced a kill for a reason that is about the test and not about the page.

**What was learnt.**

1. A merged change is not a faithful change. The control has to be checked, not assumed.
2. The reader model is a severe reviewer. It refused a change its maintainers merged, for a reason that holds up. A measure of "withhold or approve" has no room when the plain group already withholds on everything. This limit was foreseen in part (the pre-registration's rule for the case where group A withholds on none) but not in this direction.
3. The page pointed at the real defect before any reader ran: the middleware line of the spec is one of six marked as run by nothing, near the top of the walk. This is an observation on one change, not a test.
4. What model readers are given must match what a person is given, or the test measures the gap between them.
5. The guide added almost nothing to the model readers' decisions (7 against 6). Unknown whether that holds for people, who can ask it questions.

## Why not kill, and what the next cycle is

Omoju's ruling is quoted above, under cycle 3. Omoju's fuller statement, 13 December 2026:

> I decided another cycle was worth it for the following reasons. The experiment assumed the merged change did what was asked. It did not, so the hypothesis was never tested.
>
> Further, the work around it kept producing findings. First, I realized that a maintainer can merge a change that does not hold to the issue it closes. Second, on that change the Countersign page marked the spec line about static files as "run by nothing", near the top. That is one observation and not enough to say Countersign worked as intended, but it is worth following. Finally, of eight larger merged changes read while looking for pull requests to run the experiment on, four had been repaired by their maintainers weeks or months later, and two more departed from what their issue asked. So the condition Countersign is for turned out to be common in the record.
>
> I wanted another cycle to truly test the hypothesis, so that we can learn.

Claude's account of the case, for Omoju to accept, change or strike: a kill is a claim that the hypothesis was tested and failed. Here the hypothesis was not tested, because its premise failed. Stopping now would throw away the question without an answer to it. The rule's literal verdict stays on the record beside the ruling, so a reader can disagree.

**What the next cycle fixes, each tied to a lesson above.** This list was written on 11 December 2026, before the fourth cycle was designed. [`PREREGISTRATION-4.md`](PREREGISTRATION-4.md), committed on 13 December 2026, is what was decided, and it differs from this list in three ways: it plants no faults and uses real ones that maintainers repaired later; its measure is the difference between withholding on the faulty versions and withholding on the repaired ones, and the reader's reason is recorded but not judged; and people are not part of it. No reader has been run for it.

1. **The control is qualified first.** Before any departed version is built, the plain readers decide on the candidate's real version. If they do not approve it at a rate fixed in advance, the candidate is dropped and the drop is recorded. (Lesson 1.)
2. **More than one change.** One change cannot separate the page from the peculiarities of that change. (Lessons 1 and 2.)
3. **A measure with room.** Besides approve or withhold: whether the reader's reason names the planted departure, pre-registered this time and judged by a fixed procedure. (Lesson 2.)
4. **Readers get what the page shows.** The Countersign groups are given the code beside each run, as a person is. (Lesson 4.)
5. **People.** Model readers cannot click, ask the guide, or feel lost. Whether Countersign is useful to a person is the question Omoju is keen on, and no model reader answers it. (Lesson 5.)

## Cost of cycle 3

Guides for four versions $4.34; ninety decisions $8.83; $13.17 in all, as reported by the Claude sign-in used (what the API would have charged).
