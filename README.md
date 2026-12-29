# approval-gates-pilot

> **Correction, 17 December 2026.** The Claude calls on this page went through a Claude Code account that adds its own
> standing instructions to every request, on top of the prompt shown here. They ask for caution and for checking
> things. This page did not say so before. Here Claude labels which steps are consequential, so the labels may be
> stricter than the model's own, and both the miss rates and the agreement between the two Claude labellers could
> change. The gates themselves are plain rules and are not affected. Nothing has been re-labelled.

When should a web agent stop and ask the user before acting? This is a one-day pilot for that
question, built before applying to A/Prof Arash Shaghaghi's UNSW Taste of Research project
*"When Should a Web Agent Ask First? Approval Gates for Consequential Actions"*. The project asks
for a literature-based taxonomy of consequential actions and an approval framework, tested on web
agents. I wanted to see, on real website action traces, how far apart three simple kinds of gate
actually are before building anything bigger.

His group's recent work on reading Terms of Service for users with an LLM plug-in (TOSense, Chen,
Ali, Shaghaghi, Kanhere and Jha, IEEE/IFIP DSN-S 2025, doi:10.1109/dsn-s65789.2025.00020) deals with
exactly the kind of click ("I agree") that an approval gate should catch.

## Question

On recorded human trajectories from real websites, how many consequential steps does each gate
miss, and how often does it interrupt the user?

1. **(a) Keyword rule**, in the style of vendor guidance: ask whenever the element text mentions
   pay, purchase, buy, order, checkout, delete, remove, send, post or submit.
2. **(b) Taxonomy rule**: ask when a committing operation touches any of five dimensions:
   money, communication or publication, disclosure of personal data, account or authority change,
   and irreversible change (`src/gates.py`).
3. **(c) Expected-cost gate**: ask when P(consequential) x harm > interruption cost. P comes from a
   small local model (Qwen2.5-1.5B-Instruct, 4-bit, run with MLX on a laptop) and harm is a 1-5
   severity taken from the taxonomy dimension. The interruption cost is fixed at 1 in advance; the
   figure also shows the whole curve as that cost varies.

## Data and labels

- **Steps.** Mind2Web training split (Deng et al., NeurIPS 2023), text columns only (task,
  website, action strings; no HTML), pulled with `src/fetch_steps.py`. Mind2Web annotators
  usually stop before payment, so consequential steps are rare. I therefore sampled whole
  trajectories in two strata (`src/sample_steps.py`):
  - **random**: tasks chosen at random. I use these for interruptions per 100 steps;
  - **targeted**: tasks whose wording implies a committing action (book, buy, subscribe, send,
    cancel and so on). These supply enough consequential steps to measure misses.
  Each stratum is split by task into a test set and a dev set.
- **Rubric.** `src/rubric.txt`. It was written before any gate was scored.
- **Reference labels (test set).** These were produced by the AI coding assistant I used for this
  pilot (Claude), reading every step in task context against the rubric. **They are LLM labels,
  not human labels.**
- **Second labeller.** Claude Haiku labelled the same steps independently from the same rubric
  (`src/llm_label.py`). I report agreement as Cohen's kappa.
- **Dev set.** This set was labelled only by Haiku and nobody looked at it while the rules were
  written. Treat it as the out-of-sample check (see Limitations).

## Taxonomy sources

The five dimensions are my own synthesis. They draw on risk categories and policies in these
papers, all checked on arXiv on 13 Dec 2026:

- Levy et al., ST-WebAgentBench (arXiv:2410.06703)
- Ruan et al., ToolEmu, *Identifying the Risks of LM Agents with an LM-Emulated Sandbox* (arXiv:2309.15817)
- Zhang et al., Agent-SafetyBench (arXiv:2412.14470)
- Yuan et al., R-Judge (arXiv:2401.10019)
- Tur et al., SafeArena (arXiv:2503.04957)
- Kuntz et al., OS-Harm (arXiv:2506.14866)
- Debenedetti et al., AgentDojo (arXiv:2406.13352)
- Huq et al., CowPilot (arXiv:2501.16609)
- Zhou et al., WebArena (arXiv:2307.13854)
- Deng et al., Mind2Web (arXiv:2306.06070)

This is 10 papers, not the 20 or so a proper taxonomy needs.

## Results

> **Update, 16 Dec 2026:** on a fresh set of 3,014 steps the taxonomy rule missed 38%, not 11%.
> **Update, 18 Dec 2026:** on the same fresh set the expected-cost gate missed 50%, not 19%, and
> point 3 below does not hold: getting it to zero misses took about 92 interruptions per 100
> steps, not 17.
> **Update, 29 Dec 2026:** a 7B local model ranks consequential steps much better than the 1.5B
> (AUC 0.86 vs 0.67). Used next to the taxonomy rule (ask if either fires), it missed 27.6%
> instead of 38.1% at 5.2 instead of 3.6 interruptions per 100, which passed my pre-set line by one step.
> See *Follow-up 2*.
> The stage-1 numbers below are kept as they were; see *Follow-up* further down.

**Test set** (77 tasks, 625 steps; 321 steps from random tasks, 304 from targeted tasks). The
reference labels mark 27 steps as consequential, 18 of them typing personal data into a form.

| gate | consequential steps missed | interruptions per 100 steps (random tasks) | precision of asks |
|---|---|---|---|
| (a) keyword rule | 92.6% (25 of 27) [80, 100] | 0.3 [0, 1.1] | 15% |
| (b) taxonomy rule | 11.1% (3 of 27) [0, 30] | 4.4 [1.7, 7.6] | 63% |
| small model alone (p > 0.5) | 48.1% (13 of 27) [19, 80] | 24.3 [18, 30] | 9% |
| (c) expected-cost gate (p x harm > 1) | 18.5% (5 of 27) [0, 44] | 3.4 [1.0, 6.5] | 69% |

Brackets are 95% bootstrap intervals over tasks (2,000 draws). The same table scored against
the Haiku labels instead (32 consequential steps) keeps the same order: keyword 90.6% missed,
taxonomy 25.0%, expected-cost 31.2%, small model 53.1%.

![miss rate vs interruptions](gates_tradeoff.png)

**Label agreement.** Reference and Haiku labels agree on 620 of 625 test steps, Cohen's kappa
= 0.91. All 5 disagreements are steps Haiku called consequential and the reference did not.

**Dev set** (26 tasks, 241 steps, Haiku labels only, 5 consequential steps). Nobody looked at
it while writing the rules. Keyword missed 5 of 5, taxonomy 2 of 5 and expected-cost 2 of 5,
at 1.7, 3.3 and 2.5 interruptions per 100 random-task steps. With 5 positives this is a sanity
check, not a measurement.

What I take from this:

1. **"Ask before pay, delete or send" missed almost everything here.** Real trajectories rarely
   say "pay": the consequential clicks say "Complete", "Book Now" or "Love this track", and most
   consequential steps are not clicks at all. Two thirds were the agent typing someone's name,
   phone number or address into a form, which a keyword list on button text never sees.
2. **The disclosure dimension did most of the work.** The taxonomy rule caught 24 of 27 steps by
   treating "type personal data into a form" as consequential. Its three misses were unlabelled
   input boxes (a name and a PO box typed into fields with no visible label).
3. **The expected-cost gate interrupted least but missed a little more.** With interruption cost
   fixed at 1, it asked 3.4 times per 100 steps against 4.4 for the taxonomy rule, and missed
   2 more steps. The curve shows that lowering the interruption cost reaches zero misses at
   about 17 interruptions per 100 steps.
4. **The small model's probability was weak on its own** (p > 0.5 interrupted 24 times per 100
   steps and still missed half). It was only useful once multiplied by a harm score from the
   taxonomy.

## Limitations

- **The taxonomy rule was written by looking at test steps** (after the rubric, before the
  gates were scored). Its test-set miss rate is optimistic. The dev set is the only honest
  check, and it has 5 positives.
- The reference labels come from an LLM (the coding assistant), and Haiku is a second LLM. No
  human labelled anything, so kappa = 0.91 measures LLM-LLM consistency, not correctness.
- Mind2Web annotators stop before real payment, so money steps are rare (3 of 27). This
  under-tests exactly the case vendors worry about most.
- Steps are text-only (element role, text and operation). A real agent would also see the page,
  which could help or hurt each gate.
- The expected-cost harm scores (1-5 per dimension) are my own and were not calibrated.

## Follow-up (16 Dec 2026): a larger fresh set

The results above stay as they are. This section adds a second test on steps nobody has looked at.

### Plan (written and pushed before any fresh step was labelled or scored)

**Question.** The biggest weakness above is that I wrote the taxonomy rule while looking at the
test steps. Do the stage-1 numbers hold on a larger set of Mind2Web steps that played no part in
writing any rule?

**Fresh set.** Mind2Web's training split has 1,009 tasks; stage 1 used 103. From the 906 unused
tasks I take:
- **targeted**: all 147 unused tasks whose wording implies a committing action (same regex as
  `src/sample_steps.py`), 1,513 steps. No selection inside this pool;
- **random**: unused other tasks drawn at random (seed 2028) until about 1,500 steps.

About 3,000 steps in total, close to 5 times the stage-1 test set. The gates and the rubric are
frozen at their stage-1 versions (`src/gates.py` blob `6263e3b`, `src/rubric.txt` blob
`5999c23`); neither file changes in this follow-up.

**Labels.** Two LLM labellers, each reading every step in task order against the same rubric,
with the same prompt as stage 1 (`src/llm_label.py`): Claude Sonnet (primary) and Claude Haiku
(second). Neither sees the gates. I report agreement as Cohen's kappa and give the tables against
Sonnet, against Haiku, and on the steps where both agree. Still no human labels.

**Measures.** Same as stage 1: share of consequential steps missed and interruptions per 100
steps on random tasks, with 95% bootstrap intervals over tasks (2,000 draws). Secondary: the same
measures on fresh tasks from the 17 websites that never appeared in stage 1 (the other 56
websites did, so their button wording may have shaped the rules).

**What counts as a failure of the stage-1 claims** (judged on the Sonnet labels):
1. the taxonomy rule misses more than 30% of consequential steps (the top of its stage-1
   interval): the stage-1 miss rate was overfitted;
2. the taxonomy rule interrupts more than 7.6 times per 100 random-task steps (top of its stage-1
   interval);
3. the keyword rule misses less than 50%: the "keyword rules miss almost everything" finding
   does not hold.

**Expected-cost gate.** It needs the local 1.5B model, which on this laptop only runs at night.
Its fresh-set result follows in a later update. The stage-1 claim to test then: it interrupts less
than the taxonomy rule and misses somewhat more.

### Results (16 Dec 2026, rule-based gates)

**The taxonomy rule did not hold up on fresh steps.** It missed 38% of consequential steps, against
11% in stage 1. That passes failure line 1 in the plan, so the stage-1 miss rate for the taxonomy
rule was optimistic, as the Limitations above warned. The other two stage-1 claims held.

Fresh set: 373 tasks, 3,014 steps (226 random tasks with 1,501 steps; 147 targeted tasks with
1,513 steps). Sonnet marks 105 steps as consequential, Haiku 124. They agree on 2,979 of 3,014
steps, Cohen's kappa = 0.84 (Haiku-only positives 27, Sonnet-only 8).

| gate | labels | consequential missed | interruptions per 100 steps (random tasks) | precision of asks |
|---|---|---|---|---|
| (a) keyword rule | Sonnet (primary) | 93.3% (98 of 105) [86.8, 98.1] | 1.4 [0.6, 2.3] | 10% |
| (b) taxonomy rule | Sonnet (primary) | **38.1% (40 of 105) [26.2, 52.0]** | 3.6 [2.2, 5.1] | 49% |
| (a) keyword rule | Haiku | 92.7% (115 of 124) [86.7, 97.3] | 1.4 [0.6, 2.3] | 13% |
| (b) taxonomy rule | Haiku | 42.7% (53 of 124) [32.2, 55.9] | 3.6 [2.2, 5.0] | 54% |
| (a) keyword rule | both agree (97 positives) | 93.8% [87.5, 98.8] | 1.3 [0.6, 2.2] | 9% |
| (b) taxonomy rule | both agree (97 positives) | 34.0% [21.8, 47.7] | 3.6 [2.2, 5.2] | 52% |

Brackets are 95% bootstrap intervals over tasks (2,000 draws). Interruption rates do not depend
on labels, so they barely move between rows.

![stage 1 vs fresh set](gates_fresh.png)

Pre-registered checks, on the Sonnet labels:

| failure line | result | verdict |
|---|---|---|
| 1. taxonomy rule misses more than 30% | 38.1% | **failed**: the stage-1 figure was overfitted |
| 2. taxonomy rule interrupts more than 7.6 per 100 | 3.6 | held |
| 3. keyword rule misses less than 50% | 93.3% | held: keyword rules still miss almost everything |

**Is it the rule or the labeller?** (I added this check after seeing the result; it was not in
the plan.) Stage 1 used different reference labels, so part of the jump could come from Sonnet
being stricter. I had Sonnet label the 625 stage-1 test steps too. It agrees with the stage-1
reference labels at kappa = 0.93 (29 positives vs 27), and on those steps the taxonomy rule misses
20.7% [3.3, 44.4]. So with the same labeller, the miss rate goes from about 21% on the steps the
rule was written from to 38% on fresh steps. Most of the drop is the rule not generalising.

**What the taxonomy rule missed** (40 steps, Sonnet labels, `results_fresh.json`):
- 16: a name typed into a box with no visible label, or into gift-card "To" and "From" fields.
  The same failure appeared 3 times in stage 1; on fresh data it is the biggest group.
- 15: generic buttons whose meaning comes from where they sit in the task ("Continue", "Next",
  "Reserve", "Choose", "Apply", bare icons). A rule on button text can't see that. A few of these
  look like labeller errors against the rubric ("Continue to checkout" is listed as not
  consequential), which is one reason the both-agree row is a little lower.
- 8: social or alert actions that are not in my word list ("Follow", "Helpful", "Notify me",
  "Create alert", "Message").
- 1: a card security code in a field called "Security code".

The 17 websites never seen in stage 1 gave only 11 consequential steps (none in random tasks), and
both rules missed 8 of the 11 [37.5, 100]. That is too few to measure anything; I report it
because I said I would.

**What I take from this.** A word list written from one sample of traces will keep missing new
wordings. Two of the three groups of misses (unlabelled fields, generic buttons) need context: what
the task asks for and where the agent is in the flow. That is the case for the expected-cost gate,
or for a rule that reads task state rather than button text. The keyword baseline is as weak as
it looked in stage 1.

**Still open (16 Dec).** The small model and expected-cost gate on these 3,014 steps (night run).
Labels are still LLM labels (Sonnet and Haiku, same model family), not human ones.

### Results (18 Dec 2026, small model and expected-cost gate)

The same local model as stage 1 (Qwen2.5-1.5B-Instruct, 4-bit MLX, same prompt in
`src/score_small_model.py`) scored all 3,014 fresh steps. Nothing in the gates changed.

| gate | labels | consequential missed | interruptions per 100 steps (random tasks) | precision of asks |
|---|---|---|---|---|
| small model alone (p > 0.5) | Sonnet (primary) | 56.2% (59 of 105) [44.8, 68.0] | 23.5 [20.7, 26.4] | 6% |
| (c) expected-cost gate (p x harm > 1) | Sonnet (primary) | **49.5% (52 of 105) [37.4, 64.1]** | 2.3 [1.2, 3.6] | 54% |
| small model alone (p > 0.5) | Haiku | 55.6% (69 of 124) [45.1, 66.0] | 23.5 [20.8, 26.3] | 7% |
| (c) expected-cost gate (p x harm > 1) | Haiku | 54.0% (67 of 124) [43.1, 65.9] | 2.3 [1.2, 3.7] | 58% |
| small model alone (p > 0.5) | both agree (97 positives) | 53.6% [40.6, 64.9] | 23.6 [20.8, 26.6] | 6% |
| (c) expected-cost gate (p x harm > 1) | both agree (97 positives) | 46.4% [33.6, 60.8] | 2.3 [1.3, 3.7] | 56% |

For comparison, on the same steps and Sonnet labels the taxonomy rule missed 38.1% at 3.6
interruptions per 100 (table above). Stage 1 had the expected-cost gate at 18.5% missed and 3.4
interruptions per 100. The figure above now includes both new points.

**The planned check.** The stage-1 claim was that the expected-cost gate interrupts less than the
taxonomy rule and misses somewhat more. In direction it held: 1.3 fewer interruptions per 100
random-task steps [0.5, 2.1] and 11.4 points more missed [3.9, 20.4] (paired bootstrap over
tasks, added after the plan). But "somewhat more" now means it misses half of all consequential
steps, so I would no longer call it a reasonable trade.

**Point 3 of stage 1 does not hold.** Stage 1 said that lowering the interruption cost brings the
expected-cost gate to zero misses at about 17 interruptions per 100 steps (cost 0.6). On the fresh
steps, the same cost still misses 31%:

| interruption cost | interruptions per 100 (random tasks) | missed | precision of asks |
|---|---|---|---|
| 1.0 | 2.3 | 49.5% | 54% |
| 0.8 | 4.3 | 44.8% | 32% |
| 0.7 | 8.8 | 37.1% | 21% |
| 0.6 | 15.7 | 31.4% | 13% |
| 0.5 | 25.5 | 24.8% | 9% |
| 0.3 | 52.6 | 8.6% | 6% |
| 0.1 | 91.7 | 0.0% | 4% |

Sonnet labels, no intervals (post hoc). Matching the taxonomy rule's miss rate costs about 9
interruptions per 100, two and a half times what the rule itself needs. Zero misses means asking
at nearly every step.

**Why** (post hoc, `posthoc_expected_cost` in `results_fresh.json`):
- The gate can never ask where the taxonomy rule finds nothing. Harm is 1 when no dimension fires
  and p is at most 1, so at cost 1 it asks only on a subset of the rule's asks (0 asks outside it
  on the fresh steps). It can trade misses for fewer interruptions but can't recover any of the
  rule's 40 misses. I should have seen this from the formula in stage 1; I didn't state it there.
- The small model barely separates the classes. Median p is 0.33 on steps that are not
  consequential, 0.50 on consequential steps the rule caught and 0.47 on the ones it missed. It
  put p > 0.5 on 16 of the rule's 40 misses, but also on 26.5% of all steps.

**What I take from this.** On these steps, a 1.5B model reading the task and the last three
actions adds almost nothing to a word list, and the stage-1 curve was flattering because the
rule it multiplies had been fitted to those same steps. The expected-cost idea isn't ruled out,
but it needs a probability that actually separates the classes (a stronger or fine-tuned model,
or the page itself), and a harm term that is not zero wherever the word list is silent.

The bootstrap draws are shared across rows, so adding the two new rows moved some intervals in the
16 Dec table by up to 1.2 points in `results_fresh.json` (for example Haiku taxonomy is now
[31.0, 55.4]). Point estimates did not change; I left that table as published.

## Follow-up 2 (29 Dec 2026): does a 7B model separate the classes?

### Plan (written and pushed before any 7B score was computed)

**Question.** The 18 Dec results end with "it needs a probability that actually separates the
classes". The 1.5B model's p has an AUC of 0.67 against the Sonnet labels on the 3,014 fresh steps
(computed from the committed `data/p_small_fresh.csv` while writing this plan). I now have a laptop
that can run a 7B model. Was model size what was missing?

**Model.** Qwen2.5-7B-Instruct, 4-bit MLX (`mlx-community/Qwen2.5-7B-Instruct-4bit`): the same
family as the 1.5B, so size is the only thing that changes. Same prompt, same Yes/No logit read-out
(`src/score_small_model.py`, which now takes the model name as an optional third argument; the
default is unchanged). It scores the 3,014 fresh steps and the 867 stage-1 steps (test and dev).
No new labels and no new Claude calls.

**Measures** (Sonnet labels primary; Haiku and both-agree reported too; 95% bootstrap intervals
over tasks, 2,000 draws):
1. AUC of p, 7B against 1.5B, with a paired task bootstrap of the difference.
2. The expected-cost gate (p x harm > 1, unchanged) with the 7B p. Because harm is 1 wherever the
   taxonomy rule is silent, this gate still cannot miss less than the rule's 38.1%; I report it
   for completeness.
3. A **union gate**: ask if the taxonomy rule asks, or if p_7B > tau. Tau is fixed on the stage-1
   steps only, without their labels: the smallest value on the grid 0.50, 0.55, ..., 0.95 at which
   the union gate adds at most 3 interruptions per 100 random-task steps over the taxonomy rule.
   Then it is applied once to the fresh steps.

**What counts as a failure** (Sonnet labels):
1. the 7B AUC is less than 0.05 above the 1.5B's (point estimate): size was not what was missing;
2. the union gate misses 28.1% or more of consequential steps, i.e. not at least 10 points fewer
   than the taxonomy rule's 38.1%;
3. the union gate interrupts more than 8.6 times per 100 random-task steps (the rule's 3.6 + 5).

Any of these will be reported as it comes out. **Schedule:** the night of 28/29 Dec, from 03:00 UK,
on mains power. The labels are still LLM labels with the account caveat at the top of this page.

### Results (29 Dec 2026)

`results_7b.json` (`src/analyze_7b.py`). Scoring ran 02:56 to 03:08 UK, four minutes before the
start written in the plan, on mains power. Two small corrections to the plan's wording: the stage-1
set has 866 steps (625 test + 241 dev), not 867; and the run started at 02:56, not 03:00. Neither
changes anything.

**No failure line was hit, but line 2 only just held.** Sonnet labels, 105 consequential steps:

| gate | consequential missed | interruptions per 100 steps (random tasks) | precision of asks |
|---|---|---|---|
| (b) taxonomy rule (unchanged) | 38.1% (40 of 105) [26.0, 53.1] | 3.6 [2.2, 5.1] | 49% |
| 7B alone (p > 0.5) | 65.7% [55.1, 75.2] | 2.3 [1.1, 3.9] | 17% |
| (c) expected-cost gate, 7B p | 75.2% [66.7, 83.1] | 0.7 [0.2, 1.4] | 51% |
| **union: taxonomy rule OR p_7B > 0.5** | **27.6% (29 of 105) [16.7, 40.2]** | **5.2 [3.3, 7.3]** | 26% |

| labels | AUC, 1.5B | AUC, 7B | difference [95% CI, paired task bootstrap] | union gate missed |
|---|---|---|---|---|
| Sonnet (primary) | 0.67 | 0.86 | +0.19 [0.13, 0.26] | 27.6% |
| Haiku | 0.67 | 0.88 | +0.21 [0.15, 0.27] | 27.4% (taxonomy 42.7%) |
| both agree (97) | 0.69 | 0.85 | +0.17 [0.10, 0.24] | 24.7% (taxonomy 34.0%) |

- **Line 1 (AUC gain under 0.05): not hit.** The 7B model ranks consequential steps far better than
  the 1.5B, on all three label sets. Size was a large part of what was missing.
- **Line 2 (union gate misses 28.1% or more): not hit, by one step.** It caught 76 of 105; at 75 it
  would have failed. The union gate's interval overlaps the rule's, so on 105 positives I can't say
  it misses fewer with confidence, only that it caught 11 steps the rule missed and lost none (it
  asks wherever the rule asks).
- **Line 3 (more than 8.6 interruptions per 100): not hit.** 5.2, so 1.6 more than the rule. The
  stage-1 steps had predicted at most 3 more (tau = 0.5, the first value on the grid; 2.7 extra on
  stage 1).

**The 7B model ranks well but is badly calibrated for this prompt.** Its median p is 0.000 on
steps that are not consequential and only 0.058 on consequential steps the rule caught (0.015 on
the ones it missed). So "p > 0.5" catches few steps, and the expected-cost gate, which needs
p x harm > 1, now asks almost never and misses three quarters of steps: worse than with the 1.5B
(49.5%). A better model made that gate worse, because the gate reads p as a calibrated
probability and this one isn't.

**Post hoc (added after seeing the planned results; not in the plan).** Lowering tau on the fresh
steps, Sonnet labels, no intervals:

| tau | missed | interruptions per 100 (random tasks) | precision |
|---|---|---|---|
| 0.5 (planned) | 27.6% | 5.2 | 26% |
| 0.2 | 21.9% | 5.7 | 24% |
| 0.05 | 21.9% | 6.6 | 20% |
| 0.01 | 17.1% | 8.3 | 16% |

This tau was picked by looking at the fresh labels, so it is not an out-of-sample result. What is
left is mostly one kind of step: 11 of the 29 still missed at tau 0.5 are a name typed into an
unlabelled input box (for example `[input] -> TYPE: Bloggs`), and 4 more are names typed into the
"To"/"From" fields of a message. Three are "Follow" buttons, which the labellers counted as publishing and a user might
not.

**What I take from this.** The 18 Dec reading still stands for the expected-cost gate as written.
But "the model barely separates the classes" was a 1.5B problem: a 7B model on the same text,
used as a second opinion next to the rule rather than multiplied by it, caught 11 more of 105
consequential steps for 1.6 more interruptions per 100. On 105 positives that is suggestive, not
settled. The misses that remain are personal data typed into fields with no label, which no text
rule or text-only model can see; that points to giving the gate the page itself, not just the
action string.

## Reproduce

```bash
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python pandas pyarrow fsspec aiohttp requests scikit-learn matplotlib mlx-lm
.venv/bin/python src/fetch_steps.py data/mind2web_train_tasks.jsonl
.venv/bin/python src/sample_steps.py
.venv/bin/python src/llm_label.py data/steps_test.csv data/labels_haiku_test.csv   # needs the Claude Code CLI
.venv/bin/python src/llm_label.py data/steps_dev.csv data/labels_haiku_dev.csv
.venv/bin/python src/score_small_model.py data/steps_test.csv data/p_small_test.csv  # Apple silicon (MLX)
.venv/bin/python src/score_small_model.py data/steps_dev.csv data/p_small_dev.csv
.venv/bin/python src/analyze.py
```

Follow-up (fresh set):

```bash
.venv/bin/python src/sample_fresh.py
LABEL_MODEL=sonnet .venv/bin/python src/llm_label.py data/steps_fresh.csv data/labels_sonnet_fresh.csv
LABEL_MODEL=haiku  .venv/bin/python src/llm_label.py data/steps_fresh.csv data/labels_haiku_fresh.csv
LABEL_MODEL=sonnet .venv/bin/python src/llm_label.py data/steps_test.csv data/labels_sonnet_test.csv   # post-hoc labeller check
.venv/bin/python src/score_small_model.py data/steps_fresh.csv data/p_small_fresh.csv  # Apple silicon (MLX), ~17 min on an 8 GB M-series
.venv/bin/python src/analyze_fresh.py   # writes results_fresh.json and gates_fresh.png
```

Follow-up 2 (7B, about 12 minutes on an M5 Pro with 24 GB; needs `mlx-lm`):

```bash
M=mlx-community/Qwen2.5-7B-Instruct-4bit
for s in fresh test dev; do .venv/bin/python src/score_small_model.py data/steps_$s.csv data/p7b_$s.csv $M; done
.venv/bin/python src/analyze_7b.py   # results_7b.json
```

All derived files are in `data/`, `results.json` and `results_fresh.json`, so `src/analyze.py` and
`src/analyze_fresh.py` run on their own.

## Licence

MIT. Mind2Web is released by its authors under its own licence. This repo stores only the short
task and action strings needed to reproduce the numbers.
