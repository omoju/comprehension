# Countersign

Countersign helps a person get through a pull request in good time when their approval is needed. It takes you through a chain of reasoning about what the pull request was meant to do, by way of a change story built on a real traced run, with every statement marked with what it rests on, so that you can investigate for yourself. With the help of a live guide whose every statement you can check, you approve or withhold with confidence.

Countersign is built on [CodeStories](CODESTORIES.md), my earlier project in this repository. CodeStories traces a change's tests before and after the change and writes the change story. Countersign adds the page for the person who has to approve that change: what was asked, set against what the traced run shows.

*Who wrote what: the paragraphs written as "I" are Omoju's own words. The commands, the technical description and the tables were written by Claude, the AI assistant Omoju is building this with.*

## See it

**Hosted:** <https://omojumiller.com/comprehension/stories/werkzeug-pr3308/approve.html>

The full change story behind it: <https://omojumiller.com/comprehension/stories/werkzeug-pr3308/story.html>

The page shows a real, merged pull request: [pallets/werkzeug 3308](https://github.com/pallets/werkzeug/pull/3308). It is an independent prototype and not an Anthropic product.

The example was not chosen to be clean. Its maintainers merged it and its tests pass, and it leaves out one thing its issue asked for: by default, the part that serves static files does none of the new handling. On the page, that line of the spec is one of 6 of 19 marked "run by nothing", because the pull request changes no test of that part.

The guide on the hosted page is live: at each stop (one screen of the walk through the change) you can ask it a question. It runs on a small server (`countersign-worker/`) with a spending limit on its key and a limit of six questions a minute. If the limit is reached, the written guide and everything else on the page still work, and the page says the live guide is off.

## Run it on your own machine

You need Python 3.13 and [`uv`](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/omoju/comprehension.git && cd comprehension
uv venv .venv --python 3.13 && uv pip install --python .venv/bin/python -r requirements.txt
```

**The page with its written guide, no model and no key.** This rebuilds `stories/werkzeug-pr3308/approve.html` in place from the files beside it:

```bash
.venv/bin/python codestory/approve.py stories/werkzeug-pr3308 --open
```

**The page with the live guide, on your own Claude account.** Either sign in to the `claude` command line tool, or put an Anthropic API key in `.env` (copy `.env.example`; set `CODESTORY_PROVIDER` to `claude-cli` or `anthropic`). Then:

```bash
.venv/bin/python codestory/approve_serve.py stories/werkzeug-pr3308 --port 8772
```

and open `http://localhost:8772/approve.html`.

**The tests:**

```bash
uv pip install --python .venv/bin/python pytest && .venv/bin/python -m pytest tests -q
```

```bash
cd countersign-worker && npm install && npm test
```

## How it is put together

| Step | File | Uses a model? |
|---|---|---|
| Trace the change's tests before and after | `codestory/diff.py`, `codestory/diff_focus.py` | No |
| Write the change story | `codestory/review.py` | Yes |
| Set a written spec against the traced run; compute every row of the page | `codestory/approve.py` | No |
| Write the guide; check what every sentence rests on | `codestory/guide.py` | Yes, then checked by code |
| The page | `codestory/approve.template.html` | No |
| Answer a question at a stop, locally | `codestory/approve_serve.py` | Yes, then checked by code |
| Answer a question at a stop, hosted | `codestory/approve_host.py`, `countersign-worker/` | Yes, then checked by code |

A spec is a file, `spec.json`, beside the story: what was asked, one line at a time. Each line names its evidence as an example call or as tests, or names none, in which case the page shows it as run by nothing.

Every sentence of the guide carries one of six grounds: shown by the run, counted from the run, read, told, guessed, does not know. A written guide whose grounds do not hold does not reach the page. A live answer whose ground does not hold is shown as a guess.

## What is tested, and what is not

- 47 Python tests cover how rows are computed and how the guide's sentences are checked. The hosted guide's server has 6 tests of its own.
- No test covers the page's own JavaScript (the three views, the lock on the decision), `approve_serve.py`, or `experiment3/readers.py`. These were checked by hand in a browser.

## The experiments

*For a reader new to this: the repository records four experiment cycles, each with a plan committed before any result and a rule, written in advance, that says ship or kill. Countersign's test was the third. Its readers were a model asked to approve or withhold, not people. The fourth cycle is committed and not yet run. [`EXPERIMENTS.md`](EXPERIMENTS.md) has all four.*

I am a 0 to 1 builder who builds products like experiments, so I have to test them to see whether they meet their intended goal.

This experiment asked: do readers given Countersign withhold approval more often on changes that pass every check but do not do what was asked? We ran it on one real merged change, Werkzeug pull request 3308, in four versions, with three groups of readers and 90 decisions by a model reader. All 90 decisions were "withhold", and the rule said kill.

I overruled that and declared the experiment void, because the experiment assumed the merged change did what was asked for, and it did not. So the hypothesis was never actually tested. I went ahead with a new pre-registration for a fourth cycle, committed before any reader was run. It uses real faults that maintainers repaired later.

- [`PREREGISTRATION-3.md`](PREREGISTRATION-3.md): the third cycle's hypothesis and ship-or-kill rule, committed before any reader was run, with its Deviations.
- [`PREREGISTRATION-4.md`](PREREGISTRATION-4.md): the fourth cycle, committed on 13 December 2026. No reader has been run for it yet.
- [`experiment3/RESULTS.md`](experiment3/RESULTS.md): what happened.
- [`EXPERIMENTS.md`](EXPERIMENTS.md): every cycle, what went wrong in each, and what was learnt.
- [`FINDINGS-countersign-on-itself.md`](FINDINGS-countersign-on-itself.md): what turning Countersign on its own change found.

## Known faults

- The hosted guide answers only pages served from `omojumiller.com`. A copy of the page opened from your own machine shows the written guide and says live questions are off, unless you run `approve_serve.py` as above.
- The cost of writing a story follows the size of what the traced functions are handed, not the size of the change.
- A person's marks on the page are lost when the page is reloaded.

## What it cost to build and test

I spent my own money on these experiments because I am building something, and whatever you build costs something. It costs my time and it costs tokens. I don't mind the cost of the tokens, because it is refining what this product is. And the tokens are not the true cost. The cost is also my time.

| What | Cost |
|---|---|
| The Werkzeug change story | $41.86 |
| Its guide | $1.27 |
| Reader experiment: four guides and ninety decisions | $13.17 |
| A story of Countersign's own change: plan and one chapter of six | $6.88 to about $10.30 |

Costs are as reported by the `claude` command line tool, signed in to a Claude account: the amount the API would have charged for the same work.
