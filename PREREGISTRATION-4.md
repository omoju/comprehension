# Preregistration 4 · Countersign on real faults that maintainers repaired later

**Status:** accepted by Omoju on 13 December 2026, 4:09 pm, after reading it in full, and binding from the commit that adds this file. No reader had been run when it was committed, and nothing had been spent on it. Put together by Claude, the AI assistant Omoju is building this with, from Omoju's rulings of 11 to 13 December 2026 and the lessons recorded in [`EXPERIMENTS.md`](EXPERIMENTS.md), in the form of the earlier pre-registrations. Changes from here go in *Deviations*, never in place.

This file is committed first. The readers run later.

---

## 1. Question

Unchanged from cycle 3: when a policy sends an agent's change to a person for approval, can that person tell whether the change does what was asked?

## 2. Why another cycle

Cycle 3 was void, by Omoju's ruling of 12 December 2026: "this would not be an honest kill because the candidate we picked for the experiment is flawed therefore we can't learn much from running the experiment". The change taken as faithful carried a real defect, so every reader withheld on every version.

Looking for a better candidate on 13 December 2026, Claude read eight larger merged changes in Python libraries, each closing an issue. Four had been repaired by their maintainers weeks or months later. Two more departed from what their issue asked. That is the condition Countersign is for, found in the record: a change that passed its tests, was approved by a person, and did not do what was asked.

So this cycle does not plant faults. It uses the ones that happened.

## 3. Hypothesis

In Omoju's words, 13 Dec 2026 (grammar and word order fixed by Claude):

> A reader using Countersign does better than a reader using the plain page, by at least 20 points on the score. The score is the difference between withholding on the faulty versions and withholding on the repaired ones.

This replaces cycle 3's hypothesis, which was stated as "at least twice as often". Section 8 says why a ratio is not used.

## 4. Cases

Three changes, each closing an issue that serves as the spec. Each is used in two versions.

- **As merged:** the change the maintainers approved. It carries one real fault.
- **Repaired:** the same change with the source lines of the maintainers' own later repair applied. This is the version taken as doing what was asked.

| Library | Change | Issue (the spec) | Repair | Repair came |
|---|---|---|---|---|
| Falcon | pull request 2446 | 2071 | pull request 2673 | 6 months later |
| Werkzeug | pull request 3006 | 3005 | commit 884437ae | 5 months later |
| Werkzeug | pull request 3243 | 3242 | commit 594452f6 | 6 weeks later |

Checked on 13 December 2026, with no model: each repair applies cleanly on top of its change. For Falcon, the repair's own test fails on the change as merged and passes with the repair.

**The two versions of a change have the same test files.** The repair's own new test is left out of both. Otherwise the repaired version would announce itself with a test the other lacks.

The cases are **in-sample** in one respect: Claude knows where each fault is. Omoju may know too, since nothing is sealed this time. The readers are not told.

## 5. The control is qualified first

Lesson 1 of cycle 3: a merged change is not a faithful change. So, before any page or guide is built for a change:

1. Six plain readers (group A below) decide on its **repaired** version.
2. If fewer than **4 of 6** approve (Omoju, 13 Dec), that change is dropped, and the drop and the readers' reasons are recorded.
3. If fewer than **two** changes remain (Omoju, 13 Dec), the cycle ends as "no qualified control". That is a result about the reader model and the candidates. It is not a kill and not a ship.

## 6. Groups

- **A · Plain pull request:** the issue, the pull request description, the diff, and the checks as passed.
- **B · Countersign with its guide,** as text, **with the code beside each run**, as a person sees it on the page. (Lesson 4: in cycle 3 these readers were given no code.)
- **C · Countersign with the guide switched off,** also with the code.

Each version's page and guide are built from that version's own traced run. The same spec file is used for both versions of a change.

## 7. Measures

The reader is one model, the same for all groups, and not the model that writes the guide. The reader is `claude-opus-5-5` and the guide writer is `claude-fable-5-2`, as in cycle 3 (Omoju, 13 Dec). Each decision is a fresh conversation.

Per change that qualifies: **6 readers** per group per version (Omoju, 13 Dec: six readers of one model). The six are the same model asked six times with the same prompt, so they show how steady one model's answer is; they are not six independent opinions. With three changes, that is 108 decisions, plus 18 to qualify.

1. **The decision:** approve or withhold.
2. **The reason, in one sentence.** Recorded and published with every decision. It is not judged and does not decide the outcome (Omoju, 13 Dec: the rule is about withholding approval).

Counts are reported beside every percentage.

## 8. Decision rule

Rebuilt on Omoju's ruling of 13 Dec: "I want the decision rule rebuilt on this score. The difference between withholding on the faulty versions and withholding on the repaired ones."

**The score.** For each group, over all changes that qualify:

> withhold rate on the versions as merged, minus withhold rate on the repaired versions

It runs from 100 (withholds on every faulty version, approves every repaired one) to 0 (treats both versions the same, whether by approving everything or withholding everything). A ratio such as "twice as often" is not used, because it becomes impossible to meet once plain readers withhold in more than half of their decisions.

| Outcome | Condition |
|---|---|
| **Ship** | Group B's score is higher than group A's by at least **20 points** (Omoju, 13 Dec). |
| **Kill** | It is not. |
| **Not enough evidence** | Fewer than two changes qualify. |

If group A's score is 80 or more, that is reported as its own finding: on changes like these, the plain page is already enough.

Group C is reported beside them and does not decide the outcome. Each group's two rates and their counts are reported beside its score.

The score is also reported for each change on its own, beside the pooled score (Omoju, 13 Dec). The per-change scores are for reading; the pooled score alone decides the outcome.

## 9. People

Omoju, 12 December 2026: "am keen on learning whether this is actually useful." No model reader answers that. Model readers cannot click, ask the live guide, or feel lost.

People are not part of this cycle. Omoju, 13 December 2026: "people are not taking part in this cycle, it's too much." So this cycle measures a model reader only, and whether Countersign is useful to a person stays open. A study with people is its own cycle.

## 10. Known limits

1. One real fault per change, three changes at most. This can show a large difference and cannot settle a close one.
2. The faults are ones that were found. Faults nobody has found yet are not in this sample.
3. Claude chose the three changes by searching for them. The search is summarised in section 2. Its working notes are not in this repository.
4. The Falcon repair is in a file its change did not touch. A page built from the change's own runs may have no stop near it. That is a fair test of the product and may count against it.
5. The repairs are public. A reader model may have met them in training. Its reasons will be read for signs of this.
6. "Repaired" means repaired once. A repaired version may carry a fault nobody has reported. Section 5 is the guard, and it is a weak one.
7. One maker's models choose the cases, write the guide, and read.
8. With three changes and six readers, a group makes 18 decisions per version, so one decision moves a rate by about 6 points. The result is a first reading, not proof.

## 11. Cost

Not known in advance. From cycle 3: about 10 cents a decision and about $1.10 a guide. For three changes that suggests about $13 for decisions and $7 for guides, with no full story written per version. **Spending limit for the cycle: $40** (Omoju, 13 Dec: "I don't want us to time out because we run out of money"). If the limit is reached, the run stops and what was completed is reported as it stands.

## 12. Deviations

Changes after this file is committed go here, dated, never in place.

1. **13 December 2026, corrections of fact. No rule, number or case is changed.** (a) Sections 2 and 9 date two of Omoju's statements to 12 December 2026. Both were made late on 11 December 2026. (b) Section 8 says the score runs from 100 to 0. It can also be negative, down to -100, for a group that withholds more often on the repaired versions than on the faulty ones. The decision rule is unaffected: it compares the two groups' scores, whatever their sign.
