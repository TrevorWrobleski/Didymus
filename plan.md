---
layout: default
title: Four-week plan
description: What I propose to build during the Viktor Builder Fellowship in Warsaw, February 1–26, 2027.
---

# Four-week plan

February 1–26, 2027, in Warsaw.

The prototype on this site can compare two models on a small benchmark. I would like to spend February finding out whether the resulting recommendations are sufficiently reliable and sufficiently valuable for somebody to use them when a new model becomes available.

The intended deliverable is a small, open-source Python package that takes an existing benchmark export and produces a self-contained report.

```bash
didymus compare benchmark.csv --output report.html
```

The report should be intelligible to the engineer responsible for the decision without requiring that engineer to understand how the statistical model was fitted.

## Week 1: What can we actually choose?

February 1–5

I would begin with the decisions the team already makes. There is little point in identifying a class of tasks on which a particular model excels if the team cannot identify those tasks before selecting the model.

I would establish an input specification for individual task results, model configurations, execution costs and any available task characteristics. The importer would check for missing attempts, duplicated tasks, incompatible configurations and categories that cannot be identified in advance.

The first working example would use public benchmark results. I would also prepare a small artificial workspace benchmark containing recurring tasks similar to those described in Viktor's published comparisons.

**For the engineering review:** At what level does the team actually want to change a model? An entire workspace, a channel, a routine, or some other identifiable unit of work?

## Week 2: What would justify changing a default?

February 8–12

I would extend the prototype to distinguish operating costs from the consequences of unsatisfactory work.

For example, an incomplete report may require somebody to spend ten minutes checking the source material. An unnecessary notification may require no corrective work whatsoever. A message sent to the wrong customer may be unacceptable regardless of the credit saving.

The report would give break-even costs, estimates under alternative assumptions, the expected consequences at the team's actual task volumes and a list of the observations responsible for a proposed change.

I would also incorporate variation in execution expenses rather than treating an estimated average cost as known.

**For the engineering review:** Which failures can reasonably be valued in terms of additional work, and which should prevent a model from being recommended altogether?

## Week 3: Would the recommendation have worked?

February 15–19

I would compare the proposed rules with using either model everywhere, choosing by observed pass rate, and choosing a model without regard to the task category.

Where the data permit it, the evaluation would separate tasks by time or underlying task family. Several variations of the same customer request ought not to appear on opposite sides of an evaluation split and be treated as independent evidence.

The simulation study would be extended to cover smaller categories, correlated failures, variation in task frequency and errors in the grading process.

I would report the frequency with which a method makes a recommendation, how often those recommendations are wrong, and how much those errors cost.

**For the engineering review:** What result would persuade the team to adopt a different default, and what would persuade it to disregard the recommendation?

## Week 4: Can somebody else use it?

February 22–26

I would package the comparison, document the assumptions, and have somebody who did not write the code run it on a fresh set of results.

The final report would include the input checks, the recommended defaults, the alternatives considered, expected savings, uncertainty, and the individual tasks that warrant examination.

The public release would contain a reproducible benchmark comparison and the complete simulation study.

I would consider the work complete when another engineer could reproduce the public results, substitute a compatible benchmark export and explain why the report recommended a particular model.

## Why Viktor?

I can investigate the statistical properties of these estimators without spending February in Warsaw. What I cannot establish nearly as readily is which distinctions between tasks are useful to a company operating an agent, how its engineers decide that an error is tolerable, and what evidence they would require before changing the behavior of the product.

Viktor has already published comparisons that raise each of these questions. It also has a product in which a difference in the choice of model can affect the cost and quality of a considerable amount of recurring work.

That is why I would like to conduct the investigation with Viktor.

## Scope

The project does not require access to Viktor's product code or customer workspaces. Public data and simulated tasks are sufficient to develop and evaluate the package. If the team wishes to use its own benchmark results, the analysis can run locally.

I do not propose to build a live model router, a new grading system or an infrastructure for administering benchmarks during the four weeks.
