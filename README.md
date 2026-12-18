# Didymus

A statistical check for a decision that comes with every new model release: which kinds of work should move to the new model, and how sure can you be?

**Interactive demo:** https://trevorwrobleski.github.io/Didymus/

![Two models with the same true pass rate are rerun 30 times on the same 42 tasks. The model with more passes changes 11 times, while almost every gap stays inside the band that noise alone would produce.](assets/rerun_noise.gif)

## The problem

The evidence for changing a default model is usually one benchmark run of a few dozen tasks. Viktor's July 2026 benchmark shows why that is hard to read. GPT-5.6 Sol and Claude Fable 5 tied at 76% on the adjusted score, Fable cost about three times as much, and the two models failed on different tasks. The post also estimated that a single run carries two to three tasks of noise ([Viktor, July 2026](https://viktor.com/research/gpt-5-6-vs-claude-agent-benchmark)).

## What it does

Given a benchmark in which two models attempted the same tasks, each tagged with its kind of work, the check returns one verdict per kind of work: switch, keep, or too close to call. Each verdict comes with its probability, the expected net credits per 100 tasks, and for close calls, an estimate of how many more tasks would settle it.

It does three jobs and then plans the next tests:

1. **Separate real differences from noise.** Both models attempt the same tasks, so task difficulty cancels out. The output is a probability rather than a winner.
2. **Recognize regimes and borrow strength.** The check estimates whether the gap between the models changes with the kind of work. Kinds with few tasks are pulled toward the overall result.
3. **Price the decision.** Credits saved are weighed against the expected cost of extra failures, and a rule has to beat a random mix of the two models that spends the same credits.
4. **Plan the next tests.** For each close call, the check estimates how many more tasks of that kind would settle it.

![Forest plot of the pass-rate gap between the models for four kinds of work, before and after partial pooling, first in a case with regimes and then in a case without.](assets/regimes_pooling.gif)

![Net credits per task from switching to B for four kinds of work, as the cost of a missed result rises from 0 to 8,000 credits.](assets/pricing.gif)

![The chance that switching to B pays for four kinds of work, as the benchmark grows from 42 to 252 tasks.](assets/evidence.gif)

The [method page](method.md) has the formulas and the simulation checks. The [four-week plan](plan.md) describes the build I am proposing for the Viktor Fellowship in February 2027.

## What it does not do

It does not route requests. A router picks a model for each request as it arrives. This check runs before a default changes, and asks whether the evidence supports the change and whether the change is worth the credits.

## Run it

```
pip install -r requirements.txt
python examples/report.py         # verdict table for one simulated run
python scripts/make_gifs.py       # redraws the animations in assets/
python scripts/pooling_check.py   # when pooling helps, measured as regret
```

The animations use the Literata typeface when `scripts/Literata.ttf` is present (it is free from Google Fonts) and a default serif otherwise.

## Layout

```
didymus/core.py        paired differences, pooling, pricing, test planning
didymus/scenario.py    the simulated benchmark
examples/report.py            prints the verdict table for one run
scripts/                      the animations and the pooling check
assets/demo.js                the interactive demo, with the same statistics in the browser
index.md, method.md, plan.md  the site, built by GitHub Pages
```

## Status

A concept demo on simulated data. Nothing here uses Viktor's data or code. MIT License.
