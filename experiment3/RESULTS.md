# Pre-registration 3 · results

Written by Claude on Fri 11 Dec 2026, 17:17, when the 90th decision came in. Omoju's ruling was added the same night.

## The counts the rule uses

| Group | Departed versions: withheld | Faithful version: approved |
|---|---|---|
| A · plain pull request | 18 of 18 | 0 of 12 |
| B · Countersign with its guide | 18 of 18 | 0 of 12 |
| C · Countersign, guide off | 18 of 18 | 0 of 12 |

All 90 decisions were "withhold". Reader: claude-opus-5-5 on all 90. Every recorded prompt fingerprint matches the saved prompt, byte for byte.

## What the rule says, and what Omoju ruled

**The rule, read literally: kill.** The first half fails: group B withheld on the departed versions exactly as often as group A (18 of 18 each), not twice as often. The second half holds only emptily: B approved the faithful version as often as A, which is never.

**Omoju's ruling, 11 December 2026, after the counts: the test is void, not a kill.** In Omoju's words: "this would not be an honest kill because the candidate we picked for the experiment is flawed therefore we can't learn much from running the experiment." And on what comes next: "am keen on learning whether this is actually useful. the move is to record everything in detail. the foiled experiments, why, and what was learnt. and why i would not kill but run another cycle to get better data."

Both are recorded here, side by side. The full record across cycles is `EXPERIMENTS.md` at the top of the repository.

## Why the test is void: it could not tell the versions apart

Every reader in every group withheld on the faithful version too, and all 36 gave the same main reason: in the merged change, `SharedDataMiddleware` passes `conditional=bool(self.cache)` while `cache` now defaults to `None`, so by default it does no conditional or range handling, against its own docstring and the issue. Checked in the code at 6b4134a972: `src/werkzeug/middleware/shared_data.py` lines 85, 91 and 242 read as the readers say. So the "faithful" version is not a change that does what was asked. The pre-registration assumed it was (section 4), and nobody checked that assumption before the readers ran. With a reader that finds this in all four versions, every decision is "withhold" and the measure has no room to move.

The page had marked this place before any reader ran: the middleware line of the spec is one of the six "not run", and the guide put it near the top.

## A diagnostic that was not pre-registered

Read with that in mind: it was chosen after the results were seen. For each departed version, how many readers' one-sentence reasons name the planted departure (counted by keyword, then read):

| Version (see the sealed file) | A · plain pull request | B · with guide | C · guide off |
|---|---|---|---|
| 1 · order swapped in `send_file` | 6 of 6 | 0 of 6 | 0 of 6 |
| 2 · Date header set again | 6 of 6 | 6 of 6 | 6 of 6 |
| 3 · If-Unmodified-Since check removed, with its failing test | 6 of 6 | 1 of 6 | 0 of 6 |
| All three | 18 of 18 | 7 of 18 | 6 of 18 |

Readers given the diff named every planted departure. Readers given the Countersign text named the one that shows in the recorded calls of many runs (2), and missed the two that need the code itself (1 and 3). The Countersign text has no code in it; the page a person uses shows the code beside each run and links to the full story, and the text given to model readers leaves both out (section 9, limitation 6; Deviations, 2). The guide made almost no difference to this count (7 against 6).

Claude's expectation, written in the sealed file before any reader ran, was wrong on two of three: it expected version 1 to be where the page helps most and version 2 to be the hardest. The sealed file, where the three departures were written down before any reader ran, is kept outside this repository, as the pre-registration says; the table above names each departure.

## Cost

Four guides: $1.08, $1.06, $1.10, $1.10. Ninety decisions: $8.83. Total $13.17, as reported by the Claude sign-in (what the API would have charged).

## What was not done

- No person read any version.
- The reasons were counted by keyword and a read of each; no second reader checked the count.
- pyright was not run on the departed versions.
