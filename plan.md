---
title: Four-week plan
description: What I would build during the Viktor Fellowship, February 1 to 26, 2027.
---

# Four-week plan

February 1 to 26, 2027, in Warsaw. Each week ends with something the engineering review can run, and one question that the review can answer better than I can alone.

## Week 1: the comparison

**Build.** The paired comparison and partial pooling as a small Python package, with a simulator that knows the right answers. A first report on public per-task results. SWE-bench, for example, publishes which tasks each submitted system solved, and the repository each task comes from can stand in for the kind of work.

**Check.** On simulated data, the 80% intervals contain the true gap about 80% of the time.

**Question for the review.** Which kinds of work does the team already distinguish when it chooses a default, and can each one be identified before a task starts?

## Week 2: pricing

**Build.** The credit side: credits per task by model and kind of work, failure weights, verdicts, and expected net credits per 100 tasks.

**Question for the review.** How much does a needless message cost compared with a missed result? I will bring two weightings and show where the verdicts differ between them.

## Week 3: checking rules and planning tests

**Build.** Held-out evaluation against each model alone and against the same-budget random mix, the list of tasks a rule fixes and breaks, and the test planner.

**Check.** The calibration study. When the tool reports 90%, is it right about 90% of the time? This is also where the pooling trade-off described on the [method page](method.md) gets settled.

**Question for the review.** When a call is too close, should the default stay where it is, or lean toward the cheaper model?

## Week 4: handover

**Build.** One command that produces the report, documentation, a worked example on public data, and instructions for running it on an internal benchmark without sharing the results.

**Check.** Someone who did not write the code runs it on a fresh set of results and gets the same report.

## Out of scope for February

- **Routing live requests.** The tool informs the rules a router follows. It does not replace the router.
- **Viktor's product code.** The fellowship work stays outside it.
- **Viktor's private data.** The team can run the tool on its own results.
- **Grading outputs.** The tool takes pass, missed-result, and needless-message labels from an existing grader.
