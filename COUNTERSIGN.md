# Countersign

<!-- Draft of Sat 12 Dec 2026, 12:24. Claude wrote the commands and the facts. The two paragraphs marked for Omoju are Omoju's to write. Remove this note before publishing. -->

**[Omoju: one or two sentences in your own words on what Countersign is and who it is for.]**

Countersign is built on [CodeStories](README.md), my earlier project in this repository. CodeStories traces a change's tests before and after the change and writes the change story. Countersign adds the page for the person who has to approve that change: what was asked, set against what the traced run shows.

## See it

**Hosted:** `https://omojumiller.com/comprehension/stories/werkzeug-pr3308/approve.html` *(not live until this branch is merged; not yet tested)*

The page shows a real, merged pull request: [pallets/werkzeug 3308](https://github.com/pallets/werkzeug/pull/3308). It is an independent prototype and not an Anthropic product.

The guide on the hosted page is live: at each stop you can ask it a question. It runs on a small server (`countersign-worker/`) with a spending limit on its key and a limit of six questions a minute. If the limit is reached, the written guide and everything else on the page still work, and the page says the live guide is off.

## Run it on your own machine

You need Python 3.13 and [`uv`](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/omoju/comprehension.git && cd comprehension
uv venv .venv --python 3.13 && uv pip install --python .venv/bin/python -r requirements.txt
```

**The page with its written guide, no model and no key:**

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

- 47 Python tests cover how rows are computed and how the guide's sentences are checked. The hosted guide's server has 5 tests of its own.
- No test covers the page's own JavaScript (the three views, the lock on the decision), `approve_serve.py`, or `experiment3/readers.py`. These were checked by hand in a browser.

## The experiments

**[Omoju: your own words on the experiments and what you decided.]**

- [`PREREGISTRATION-3.md`](PREREGISTRATION-3.md): the hypothesis and the ship-or-kill rule, committed before any reader was run, with its Deviations.
- [`experiment3/RESULTS.md`](experiment3/RESULTS.md): what happened.
- [`EXPERIMENTS.md`](EXPERIMENTS.md): all three cycles, what went wrong in each, and what was learnt.
- [`FINDINGS-countersign-on-itself.md`](FINDINGS-countersign-on-itself.md): what turning Countersign on its own change found.

## Known faults

- The Werkzeug page counts 710 tests. The true number is 278: the tracer counted a test again for each later test file. The rows are not affected. *(To be corrected before publishing, or stated here if not.)*
- The cost of writing a story follows the size of what the traced functions are handed, not the size of the change.
- A person's marks on the page are lost when the page is reloaded.

## What it cost to build and test

**[Omoju: your sentence on having spent money on this.]**

| What | Cost |
|---|---|
| The Werkzeug change story | $41.86 |
| Its guide | $1.27 |
| Reader experiment: four guides and ninety decisions | $13.17 |
| A story of Countersign's own change: plan and one chapter of six | $6.88 to about $10.30 |

Costs are as reported by the Claude sign-in used: what the API would have charged.
