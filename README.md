# comprehension

Prototypes for the future of code comprehension. Premise: more and more code is written by agents and read by
nobody, and reading code you didn't write doesn't scale. Comprehension has to become something you can check,
not something you take on trust.

## What is here

Two projects. Countersign is built on one part of CodeStories, the change story, which has its own row here.

| Project | What it is | See it | Read more |
|---|---|---|---|
| **Countersign** | The page for the person asked to approve a change: what was asked, set against what a traced run shows | [A real pull request, with a live guide](https://omojumiller.com/comprehension/stories/werkzeug-pr3308/approve.html) | [`COUNTERSIGN.md`](COUNTERSIGN.md) |
| **CodeStories** | A repository, or a change to one, explained as a story that follows its data through one real run | [Ten stories](https://omojumiller.com/comprehension/stories/) | [`CODESTORIES.md`](CODESTORIES.md) |
| **ChangeStories** (part of CodeStories) | A pull request explained for its reviewer, from its own tests run before and after the change | [unjs/ufo pull request 313](https://omojumiller.com/comprehension/stories/ufo-pr313/index.html) | [`CODESTORIES.md`](CODESTORIES.md#tell-the-story-of-a-change) |

Both are built as experiments: a hypothesis and a ship-or-kill rule committed before any result. The record of every
cycle, including the ones that went wrong, is [`EXPERIMENTS.md`](EXPERIMENTS.md).

## Countersign

More and more changes are written by agents, pass every check, and are sent to a person because a policy says a person
has to stand behind them. Countersign is the page for that person.

- **What was asked, against what ran.** A spec, one line at a time, is set against a traced run of the change's tests
  before and after the change. Each line shows the runs behind it, or shows that nothing ran it. No model computes
  these rows.
- **A guide that cannot hide anything.** A model writes a guide that orders what to look at first. It cannot remove
  anything from the page, and the decision stays with the person.
- **Every sentence says what it rests on.** Shown by the run, counted from the run, read in the spec or the code, told
  by someone, guessed, or not known. Code checks each mark: a written sentence whose source does not hold never reaches the page, and a live
  answer whose source does not hold is shown as a guess.
- **You can ask it.** At every stop the guide answers questions live, under the same marks.

**See it:** [the approval page for pallets/werkzeug pull request 3308](https://omojumiller.com/comprehension/stories/werkzeug-pr3308/approve.html),
and [the full change story behind it](https://omojumiller.com/comprehension/stories/werkzeug-pr3308/story.html). The
example was not chosen to be clean: the change was merged, its tests pass, and it leaves out one thing its issue asked
for, which the page marks as run by nothing.

**Run it, how it is put together, what is tested, and what it cost:** [`COUNTERSIGN.md`](COUNTERSIGN.md).

**Whether it works is not yet known.** Its first test was ruled void and a second is committed and not yet run:
[`EXPERIMENTS.md`](EXPERIMENTS.md), [`PREREGISTRATION-4.md`](PREREGISTRATION-4.md).

Countersign stands on a CodeStories change story.

## CodeStories

Reading code you did not write does not scale. CodeStories explains a repository, or a change to one, as a story that
follows its data through one real run of its intended use.

- **The plot is a run.** A model writes the intended-use scenario; a tracer records every call into the repository
  with its arguments and return values. Chapters are spans of that trace.
- **Every claim links to the lines,** as a permalink at a pinned commit. If the code moves on, the story fails like a
  test and points at the passage.
- **Every chapter has a proof that runs.** It replays the run up to that point and asserts the values the story shows.
  Proofs that cannot fail are rejected.
- **A repository or a change.** The same machinery tells the story of a pull request: [ChangeStories](#changestories),
  below.

**See it:** [ten stories of Python libraries](https://omojumiller.com/comprehension/stories/), each with the chart of
the run, the story, and the code it cites side by side.

**Make a story of your own repository, the stages, and what it cannot do yet:** [`CODESTORIES.md`](CODESTORIES.md).

**Whether it works was tested, and the rule said kill.** In a preregistered comparison with generated documentation,
stories helped a reader a great deal and were not more accurate. Both the rule's verdict and Omoju's are published:
[`EXPERIMENTS.md`](EXPERIMENTS.md), [`CODESTORIES.md`](CODESTORIES.md#is-it-better-than-generated-documentation).

## ChangeStories

A pull request is read by someone who did not write it, and a diff shows what moved, not what the change does. A
change story explains a pull request for its reviewer. It is the part of CodeStories that Countersign is built on.

- **The change's own tests are the plot.** They are run under a tracer on the code before the change and on the code
  after it. The story follows the same data through both versions.
- **Three things, kept apart.** What the change makes true, what it keeps true, and what no test reaches. A changed
  function that no test runs is listed as unexercised.
- **A proof has to fail before the change.** Each chapter's proof is a whole test file in the repository's own runner.
  A chapter that claims a difference must pass after the change and fail before it, so a proof cannot merely restate
  the code.
- **Every claim links to the lines,** on the side it is about: the code before the change or the code after it.

**See it:** [unjs/ufo pull request 313](https://omojumiller.com/comprehension/stories/ufo-pr313/index.html) (TypeScript)
and [pallets/werkzeug pull request 3308](https://omojumiller.com/comprehension/stories/werkzeug-pr3308/story.html)
(Python).

**Make one for a pull request of your own:** `.venv/bin/python codestory/review.py <repo> --pr <number> --open`. It
needs a model: an API key, or your Claude or ChatGPT login. With a key, each story costs money to write. Python packages tested with pytest, and TypeScript and
JavaScript packages tested with Japa or Vitest, so far. Set up and stages:
[`CODESTORIES.md`](CODESTORIES.md#tell-the-story-of-a-change),
[`codestory/README.md`](codestory/README.md#a-change-instead-of-a-repository).

**Whether it works has not been tested.** The experiment that would test it, whether reviewers use a story posted on a
pull request, was written and not started: [`EXPERIMENTS.md`](EXPERIMENTS.md).

## Rules of the project

Two-week cycles with a date and a kill criterion set in advance. Plain formats (Markdown, JSON, git permalinks)
and swappable models. Demonstrations before documents. Public by default: no private data, no secrets.
Claude writes the code, the technical docs and the stories; the essays and talks are Omoju's.

## License

Apache License 2.0 (see `LICENSE` and `NOTICE`). The stories quote the repositories they describe under those projects'
own licenses, with permalinks as attribution.
