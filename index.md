---
title: Didymus
description: When a new AI model comes out, which kinds of work should move to it, and how sure can you be? A statistical check with an interactive demo.
---

# Didymus

Each new model release puts the same question to a team that runs an AI agent: should some of the work move to the new model? Usually the evidence is one benchmark run of a few dozen tasks.

Viktor's July 2026 benchmark shows why that evidence is hard to read. GPT-5.6 Sol and Claude Fable 5 tied at 76% on the adjusted score, and Fable cost about three times as much. They failed on different tasks: the GPT models stopped digging too early when gathering months of history, and the Claude models messaged a user after a sync found nothing new. The post also estimated that a single run carries two to three tasks of noise ([Viktor, July 2026](https://viktor.com/research/gpt-5-6-vs-claude-agent-benchmark)).

This project turns a run like that into a decision for each kind of work: switch, keep, or too close to call. Each verdict comes with the probability behind it, the credits at stake, and for close calls, an estimate of how many more tasks would settle it.

## Try it

The data are simulated. Model A is the current default. Model B is a new release that costs about a third as much. In the first run shown, both pass 32 of 42 tasks, but not the same 32.

<div id="demo" class="demo" data-seed="2092"></div>
<noscript><p>The demo needs JavaScript. The animations below show the same steps.</p></noscript>
<script src="{{ site.baseurl }}/assets/demo.js" defer></script>

Some things to try:

- Press **Rerun benchmark** a few times. The "more passes" column changes often. The verdicts change much less, and the note under the table counts both.
- Raise the cost of a missed result. Research stops being worth switching, even though B saves credits on every research task.
- Make a needless message cost as much as a missed result. Status questions move toward B, although the two models pass them about equally often.
- Increase the benchmark to 168 tasks. More of the close calls resolve.

## How it works

The method does three jobs and then plans the next tests. The formulas are on the [method page](method.md).

### Separate real differences from noise

<picture>
  <source srcset="assets/rerun_noise.png" media="(prefers-reduced-motion: reduce)">
  <img src="assets/rerun_noise.gif" width="800" height="450" loading="lazy" alt="Two models with the same true pass rate are rerun 30 times on the same 42 tasks. The model with more passes changes 11 times, while almost every gap stays inside the band that noise alone would produce.">
</picture>

Both models attempt the same tasks, so task difficulty cancels out. A task that both models pass, or both fail in the same way, says nothing about which one is better; only the disagreements count. The output is a probability rather than a winner, so a two-task gap in one run does not become a decision.

### Recognize regimes and borrow strength

<picture>
  <source srcset="assets/regimes_pooling.png" media="(prefers-reduced-motion: reduce)">
  <img src="assets/regimes_pooling.gif" width="800" height="450" loading="lazy" alt="Forest plot of the pass-rate gap between the models for four kinds of work. In the first case, research favors A and scheduled syncs favor B, and pooling leaves them apart. In the second case, the kinds of work are alike, and pooling pulls them toward the overall gap.">
</picture>

A regime is a kind of work, identifiable before a task starts, where a different model wins by more than noise would explain. The method estimates how much the gap between the models varies from one kind of work to another. When the spread is about what noise produces, every kind is pulled toward the overall result, and one default is enough. When the spread is larger, each kind keeps most of its own estimate, and defaults can differ by kind of work. Kinds with few tasks are pulled the most, so six lucky tasks cannot set a default.

### Price the decision

<picture>
  <source srcset="assets/pricing.png" media="(prefers-reduced-motion: reduce)">
  <img src="assets/pricing.gif" width="800" height="450" loading="lazy" alt="Four panels show the net credits per task from switching to B as the cost of a missed result rises from 0 to 8,000 credits. Research moves from switch to keep, status questions and stale-instruction cleanup move from switch to too close to call, and scheduled syncs stay on switch.">
</picture>

Switching pays when the credits saved outweigh the expected cost of the extra failures. The team decides what a missed result costs in credits, and whether a needless message costs less, the same, or more. A rule is then compared with a random mix of the two models that spends the same credits. Any blend of a cheap model and an expensive one spends less than the expensive one alone, so spending less proves nothing. Beating the random mix shows that the rule sends each kind of work to the model that handles it better.

### Plan the next tests

<picture>
  <source srcset="assets/evidence.png" media="(prefers-reduced-motion: reduce)">
  <img src="assets/evidence.gif" width="800" height="450" loading="lazy" alt="Bars show the chance that switching to B pays for each kind of work as the benchmark grows from 42 to 252 tasks. Scheduled syncs settle on switch almost at once, research settles on keep at about 125 tasks, stale-instruction cleanup only at the end, and status questions never settle because they sit near break-even.">
</picture>

For each close call, the method estimates how many more tasks of that kind would likely settle it, assuming the current estimate holds. New tasks can then go where they might change a decision. When a kind of work sits near break-even, the report says so: either choice costs about the same, and more testing buys little.

## What this does not do

It does not route requests. A router picks a model for each request as it arrives, following rules that someone has already set. This check runs before those rules change. It asks whether the evidence supports the change, and whether the change is worth the credits.

## Status

This is a concept demo. Everything here runs on simulated data, and nothing uses Viktor's data or code. The full version is my proposal for the Viktor Fellowship in February 2027, described in the [four-week plan](plan.md). The Python prototype behind these figures is in the [repository]({{ site.github.repository_url | default: "https://github.com/TrevorWrobleski/Didymus" }}).
