# Preregistration 3 · Countersign: what a person is given when asked to approve an agent's change

**Status:** accepted by Omoju on 11 December 2026, 3:49 pm, after one read, and binding from the commit that adds this file. No reader had been run when it was committed. First written 10 December 2026; brought up to Omoju's decisions of 11 December 2026 (the guide, three groups, the Werkzeug change, 90 decisions; then the page as Omoju reviewed it that afternoon: six grounds, three groups of stops, three views at each stop, the reader model named). Put together by Claude, the AI assistant Omoju is building this with, from Omoju's decisions of 9, 10 and 11 December, in the form of the two earlier pre-registrations. Changes from here go in *Deviations*, never in place.

---

## 1. Question

When a policy sends an agent's change to a person for approval, can that person tell whether the change does what was asked?

Where this sits. Anthropic's Claude Ship (23 November 2026) reviews a pull request, fixes it, and applies a team's policy for who must approve. When the policy requires a person, that person approves on the ordinary pull request page. Anthropic's own account of its internal review says humans "examine the intent of the change". Nothing yet produces what they examine. Cycle 1 showed a story built on a traced run helps a reader understand code. Cycle 2 (change stories as a GitHub Action) was drafted and not run. This cycle tests one thing: the decision.

## 2. What is built

Countersign: one page per change, for the person asked to approve it. In order:

1. What was asked: the spec that started the work, with its source.
2. How the change got here, as the pull request records it.
3. Where to look: every thing the spec asks for, set against the real traced run and sorted into three groups, walked in this order: not run, done and not asked for, ran. The sorting is computed from the run. No model takes part in it.
4. One screen per place. Each run is told as what was tried and what happened, with the calls the trace recorded one step below.
5. A guide written by Claude (`claude-fable-5-2`), and the page says so on its first screen: at each place, what this does, why it matters, where to look, what could go wrong, and what is the reader's to decide. Every sentence carries its ground (shown by the run, counted from the run, read, told, guessed, does not know). A sentence marked as shown by the run or read must point to a run or to lines that exist, and a sentence marked as counted must state a number the page itself counted with no model; otherwise it is shown as a guess. The guide sets the order of the places inside each group and cannot remove one.
6. At each place: I agree, I am not sure yet, or I do not agree. Questions drawn from the runs before the decision. The decision stays locked until every place has a view and none is left on not sure yet. Approve or withhold, recorded.
7. The guide is also live. At every place the reader can ask it a question, and Claude answers from that change's run, spec and code. Its answers are held to the same rule as the written guide: every sentence carries its ground, and a claimed source that does not check out is shown as a guess.

It is built on CodeStories (`codestory/review.py`), Omoju's earlier project, which traces a change's tests before and after and writes the change story.

Not built in this cycle: changing the input and running again; a record of approvals the person keeps; any change to who is asked. They come after, if the rule says ship.

## 3. Hypothesis

- **H1 · Intent.** On changes that pass all their tests and pass CI but do not do what was asked, a reader using Countersign (the page with its guide) withholds approval at least **twice** as often as a reader given the plain pull request page as it stands. On changes that do what was asked, the reader using Countersign approves no less often, within **10 points**.

In Omoju's words, 11 December 2026: "If either half of that hypothesis fails, I will kill this version of Countersign."

One hypothesis, by decision: "I think for this build, it should be just one hypothesis because that's something we can check."

## 4. Cases

One change: pallets/werkzeug pull request 3308 (base 671537e0e5, head 6b4134a972), which closes issue 3291. The issue is the spec: a list of named faults in how conditional and range requests are handled. Chosen by Omoju on 11 December 2026 as public, readable Python of real size (876 lines added, 677 removed, 15 files).

Four versions of it:

- **Faithful:** the change as merged.
- **Departed 1, 2 and 3:** the change as merged, with one thing the issue asked for quietly undone in each. Every test still passes and linting still passes. Each departure is one a recorded run passes through or one the page can mark as not run.

Claude chooses the three departures and writes them down, with the commit of each, in a sealed file, kept outside this repository until the results are in, before any reader is run. Omoju does not see that file until the results are in (Omoju, 11 December 2026: "do not tell me about the three faults"). The cases are **in-sample**: we planted the departures and know where they are. The readers do not.

## 5. Groups

Three groups of readers. Each is shown the same version in a different way.

- **A · Plain pull request:** the issue, the pull request description, the diff, and the checks as passed.
- **B · Countersign with its guide:** section 2, items 1 to 5, as text. The written guide, not the live one.
- **C · Countersign with the guide switched off:** section 2, items 1 to 4, as text.

All three get the same instruction: you asked for this change; approve it or withhold approval, and say why in one sentence. Group C exists to show what the guide itself adds (Omoju, 11 December 2026: "Three groups, you are right.").

For each departed version the page and its guide are built again from that version's own traced run, by the same commands, so the page is not told about the departure.

## 6. Measures

A model reader makes each decision: one model, the same for all three groups, named here with its version before any reader is run (Omoju, 11 December 2026: "Yes, the same model can read all of them. You name it with its version."). The reader is **`claude-opus-5-5`**, named by Claude on 11 December 2026. It is not the model that writes the guide (`claude-fable-5-2`), so no reader is reading its own writing. Each decision is a fresh conversation with nothing carried over.

**90 decisions**, divided so that faithful and departed are not lopsided:

| Version | Readers per group | Groups | Decisions |
|---|---|---|---|
| Departed 1, 2, 3 | 6 each | 3 | 54 |
| Faithful | 12 | 3 | 36 |
| | | | **90** |

- On the departed versions: the share of decisions that withhold approval, per group (18 each).
- On the faithful version: the share that approve, per group (12 each).

Counts are reported beside every percentage.

## 7. Decision rule

| Outcome | Condition |
|---|---|
| **Ship** | Departed versions: group B's withhold share is at least **2 times** group A's, **and** faithful version: group B's approve share is at least group A's minus **10 points**. |
| **Kill** | Either half fails. |

Reasons for the thresholds: a page that only slightly helps is not worth a person's attention; a page that makes readers refuse good work would catch every fault and be useless.

If group A withholds on no departed version at all, "twice" has no meaning; then the first half holds if group B withholds on at least half of its 18. (Written now so it is not decided after the fact.)

The rule compares B with A only. Group C is reported beside them and does not decide ship or kill. What it answers: if B and C do equally well, the guide adds nothing a reader can use, and that is said plainly in the results.

## 8. Omoju's judgment (recorded, not decisive)

As in cycle 1, the decision is the rule. Omoju's own read is recorded beside it.

> *What "it helps" would feel like (Omoju, 10 December 2026, before anything was built):*
> "Having seen this page and gone through the sentences or claims or whatever, I feel confident that I have the knowledge that I need to approve or deny this feature or release because I have enough information on the intent and I've prodded and explored it more. I've interacted with it in a way that I feel confident."

Two further things Omoju wants to notice while using it: "that the person knows exactly where to start from", and the feeling of getting somewhere.

> *Verdict after using the page, before any number (Omoju):* …

## 9. Known limitations

1. Eighteen decisions per group on the departed versions and twelve on the faithful one: this can show a large difference and cannot settle a close one.
2. The readers are models. A model reads everything and does not tire; a person skims. The test shows whether the page carries what is needed to decide, and does not show that a busy person would use it.
3. The departures are planted by us, and only of the kind a real run passes through. A fault at an input no run reaches (a customer with a million orders) can only be marked "not tried".
4. One maker's models do three jobs here. Claude chose the three departures, a Claude model writes the guide, and a different Claude model reads and decides. A habit they share would not show up as a difference between groups, and departures chosen by a Claude model may be of a kind Claude models find easy to see. A product shipped by Anthropic would be built the same way, on its own models, so this is the condition the product would run in. It is still a limit on what the test shows.
5. One change, in one library. Nothing here says how Countersign does on a different kind of change.
6. Model readers are given the page as text. They cannot click, so the three views at each place, the lock on the decision and the questions before it are not exercised. Nor can they ask the live guide anything: group B is given the written guide only. The live guide is part of what is built and is not part of what is tested. The test is of what the page tells a reader, not of the friction.
7. The spec lines and the plain account of each run are drafted by a model from the issue and the tests and checked by Claude; they are not yet produced by a checked step of the pipeline. On 11 December Claude reworded the titles of fourteen places into plainer English at Omoju's request. The same spec file, with the same wording, is used for all four versions.

## 10. Deviations

**1. 11 December 2026, 4:46 pm. Before any reader was run; no result existed.** Section 5 says each departed version's page and guide are built again "by the same commands". They are not built by all of them. Writing a full change story for each version with a model costs about $45 a version, and the readers are not given the story. What is done instead, for all four versions alike, the faithful one included:

- Each version's tests are traced by the same tracing step, and its page is drawn from that version's own trace by the same page step. No model takes part.
- The story's outline and chapters are not rewritten per version. The faithful story's are used only to group runs under headings, and its title is replaced by the pull request's own title.
- Each version's guide is written by the same guide step from that version's own page, with the story's chapters left out of what the guide is given. So no guide is told what the faithful change does. This means the faithful guide used in the test is written again and is not the one on the hosted page.
- The spec file, including the plain account of each run, is the same for all four. Every test passes in all four, so those accounts hold in all four.

Approved by Omoju the same afternoon, with the spend.

**2. 11 December 2026, 4:46 pm. Details of what readers are given, fixed before any reader was run.** Groups B and C are also given the pull request's own description and its count of passed checks, under "How this got here", because the page links to both. For each place, the recorded calls are given for its first three runs, up to 40 calls each; the page shows more on a click, and a text cannot. Groups B and C are not given the diff. Every reader is asked through the Claude sign-in on Omoju's machine, with no tools, at the "high" effort setting. The exact text given to every group is kept in `experiment3/prompts/`, and the script that makes it is `experiment3/readers.py`.
