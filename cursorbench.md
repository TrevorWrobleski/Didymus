---
layout: default
title: Which model settings are worth paying for?
description: Estimated error bars for CursorBench 4.1, and which of 33 model settings are worth paying for.
wide: true
---

# Which model settings are worth paying for?

**CursorBench 4.1 with estimated error bars.** Research note, December 22, 2026

[Results](#results-at-a-glance) · [Recommendations](#recommendations-in-detail) · [Method](#how-i-worked-this-out) · [Reproduce it](#how-to-reproduce-this) · [Evidence](#evidence) · [Limits](#what-this-does-not-cover) · [Sources](#data-and-sources)

## Summary

CursorBench scores AI models on real coding tasks and reports what each task costs, which is useful, but it does not say how precise those scores are. To determine which model is the better choice to use with a fixed budget, I thought it would be helpful to at the very least eliminate the worst performing models by cost. This also meant that I needed to estimate the precision of the model estimates, as Cursor does not include error bars in its current benchmark scores. I decided to focus on seven current models at every published power setting. This meant estimating 33 different values and then comparing them to figure out which are the worst value for performance and which are most worth using, at least for tasks that were tested in Cursor.

## Results at a glance

Depending on budget, the recommendation changes:

1. **Up to \$0.10 per task:** Muse Ember 1.1 at Max
2. **Up to \$2:** GPT-6.2 Sol at Max
3. **Up to \$4:** Claude Opus 5.6 at High
4. **Up to \$7:** GPT-6.3 Astra at Extra High, or Gemini Neon at High
5. **Any budget:** GPT-6.3 Astra at Max

### Ruled out

There were eleven settings (out of the 33) that are clearly beaten by something that costs the same or less, so it is hard to see a case for paying for them if you are starting from scratch. These are every Claude Fable 5.2 setting, every Grok 4.7 setting, GPT-6.2 Sol at Low, and Gemini Neon at Low.

[![Grid of seven models by five power settings, marked top pick, worth using, toss-up, skip, or avoid]({{ '/assets/cursorbench-use-or-avoid.png' | relative_url }})]({{ '/assets/cursorbench-use-or-avoid.png' | relative_url }})

*Figure 1. The verdict for every setting. Red boxes are the eleven I ruled out.*

### How confident?

I'm more confident about what to avoid than about the exact order of what to buy. Nine of the 11 exclusions hold even when my assumptions about benchmark size and luck are all set against me at once. The recommendations are more of a mixed bag. The step from Ember to Sol is clear in every test, and the step from Sol to Astra is clear unless the benchmark is much smaller than I think. The other steps, however, are best guesses and should be read that way.

## Recommendations in detail

**Table 1. What to use at each price point**

| Average cost per task | Use | Score | Cost | Chance it is the best model in range | Worth stepping up if a solved task is worth more than |
|---|---|---|---|---|---|
| Up to \$0.10 | Muse Ember 1.1, Max | 47.1% | \$0.06 | Only option | n/a |
| Up to \$2 | GPT-6.2 Sol, Max | 57.3% | \$1.67 | 63% (Astra 37%) | \$16 |
| Up to \$4 | Claude Opus 5.6, High | 61.0% | \$3.25 | 88% (Neon 6%) | \$43 |
| Up to \$7 | GPT-6.3 Astra, Extra High | 64.4% | \$6.49 | 60% (Neon 34%) | \$95 |
| Any budget | GPT-6.3 Astra, Max | 67.7% | \$11.36 | 78% (Neon 18%) | \$148 |

The last column is there to help you pick a row. It is the extra cost of moving up one row, divided by the extra tasks solved. If a failed task costs you more than that in time or rework, then moving up pays for itself. For example, moving from Ember to Sol costs about \$16 for each additional task solved.

Two of these are close calls:

- **Up to \$7:** Neon at High (63.7%, \$6.54) is as good a choice as Astra at Extra High.
- **Up to \$4, if you set Opus 5.6 aside:** Neon at Medium (57.7%, \$3.07) and Sol at Max are too close to call.

**Table 2. What to avoid, and what to use instead**

| Avoid | Use instead | What you gain |
|---|---|---|
| Claude Fable 5.2, every setting | Opus 5.6 at High in place of Low. Astra at High, Extra High, or Max in place of the rest. | 6 to 9 points, for 15% to 76% less |
| Grok 4.7, every setting | Opus 5.6 at Low in place of Low. Astra at High or Extra High in place of the rest. | 16 to 27 points, for 6% to 36% less |
| GPT-6.2 Sol at Low | Muse Ember 1.1 at Max | 8.7 points, for 83% less |
| Gemini Neon at Low | GPT-6.2 Sol at Extra High | 8.3 points, for about the same price |

There are seven more settings that I could not rule out, but that I also see little reason to choose:

- **Probably beaten:** Opus 5.6 at Extra High and Max, Neon at Medium, and Astra at Low.
- **Matched by a rival at about the same price:** Neon at High, Astra at Medium, and Opus 5.6 at Medium.

## How I worked this out

### The idea

It helps to think of a benchmark as an exam. A model's score depends on its ability, but it also depends on two kinds of luck:

- **Which questions were on the exam.** A different, equally fair set of coding tasks would suit some models better and others worse.
- **How the model did on the day.** AI models do not give the same answer every time, so the same model can pass a task on one attempt and fail it on the next.

A margin of error is an estimate of how far those two kinds of luck could move a score. If the gap between two models is larger than the margin, the difference is probably real. If it is smaller, it could just be luck.

It also matters that all of the models sit the *same* exam, so a hard question hurts most of them at once. This means that a comparison between two models is more precise than either score is alone.

If I had Cursor's task-by-task results, I could calculate all of this directly, but Cursor only publishes the averages. Instead, I measured how large each kind of luck is on two similar public benchmarks, and then applied those measurements to Cursor's published scores.

### Step 1. Measure the luck on benchmarks that publish details

Terminal-Bench 2 and DeepSWE also test AI models on long coding tasks, and both have enough detail available to measure luck directly. I needed two numbers:

- **The rerun share:** how much of the variation comes from the same model passing and failing the same task on different attempts.
- **The overlap:** how strongly two models agree on which tasks are hard, from 0 (not at all) to 1 (completely).

**Table 3. What I measured**

| Quantity | Measured on | Result | Value I used |
|---|---|---|---|
| Rerun share | Terminal-Bench 2, 38 agents | 0.36 | 0.40 |
| Rerun share | DeepSWE, 58 configurations | 0.48 | 0.40 |
| Overlap, two different models | Terminal-Bench 2, 472 pairs | 0.65 | 0.65 |
| Overlap, one model at two settings | Terminal-Bench 2, 60 pairs | 0.74 | 0.75 |

*Code: [section 3]({{ '/cursorbench-kit/cursorbench-analysis.html' | relative_url }}#3-where-the-noise-settings-come-from) of the analysis.*

### Step 2. Work out how big CursorBench is

More tasks mean less luck, so the size of the benchmark matters, and Cursor does not publish it. The scores themselves do hold a clue, however. If every task is marked pass or fail, then a score has to be a whole number of passes out of a whole number of attempts. A score of 67.7% is impossible with 100 attempts, for instance.

I searched for the smallest number of attempts that could produce all 105 published scores, and the answer was 962. At 3 to 5 attempts per task, that means roughly 190 to 320 tasks.

I settled on **200 tasks with 5 attempts each** (the figures call attempts "runs"). To be cautious, I also ran everything with **110 tasks and 4 attempts each**, which is closer to the size of similar public benchmarks.

*Code: [section 4]({{ '/cursorbench-kit/cursorbench-analysis.html' | relative_url }}#4-how-big-is-the-benchmark).*

### Step 3. Calculate the variance and the margin of error

Variance measures how much a result would bounce around by luck. It is useful here because separate sources of luck can be added together. The margin of error is then 1.96 times the square root of the variance, which covers 95% of cases.

Table 4 walks through one comparison in full: Fable 5.2 at High (56.5%, \$10.51) against Astra at Extra High (64.4%, \$6.49).

**Table 4. Where the variance comes from (in squared points)**

| Source | Fable 5.2 High | Astra Extra High | Gap between them |
|---|---|---|---|
| Which tasks were chosen | 7.4 | 6.9 | 14.3 |
| Luck on reruns | 1.0 | 0.9 | 1.9 |
| Shared task difficulty, which cancels out | n/a | n/a | −9.3 |
| **Total variance** | **8.4** | **7.8** | **6.9** |
| **95% margin of error** | **±5.7 points** | **±5.5 points** | **±5.1 points** |

Astra leads by 7.9 points, which is more than the 5.1-point margin, and it also costs less. That is why Fable 5.2 at High is marked "avoid."

Two things stood out to me:

- **Most of the uncertainty comes from the choice of tasks.** It accounts for 88% of the variance in a single score, so running the same tasks more times would barely help. Adding tasks would.
- **Using the same tasks helps a great deal.** Without the shared-difficulty row, the margin on this gap would be nearly ±8 points.

<details markdown="1">
<summary>The formulas</summary>

For a setting with score `p`, let `v = p(1 − p)`. `N` is the number of tasks, `K` the attempts per task, `w` the rerun share, and `r` the overlap.

```text
Which tasks were chosen = v × (1 − w) / N
Luck on reruns          = v × w / (N × K)
Shared difficulty       = 2 × r × (1 − w) × sqrt(vA × vB) / N
Gap variance            = (first two rows for A) + (first two rows for B) − shared difficulty
95% margin              = 1.96 × sqrt(variance)
```

</details>

*Code: [section 5]({{ '/cursorbench-kit/cursorbench-analysis.html' | relative_url }}#5-error-bars-for-every-setting).*

### Step 4. Turn margins into verdicts

I compared each setting with every setting that costs the same or less.

| Verdict | Rule |
|---|---|
| **Avoid** | One of them scores higher by more than the margin of error |
| **Skip** | At least a 75% chance that one of them is truly better |
| **Toss-up** | A 50% to 75% chance |
| **Worth using** | Less than a 50% chance |

To get those chances, I simulated 200,000 sets of "true" scores that are consistent with the published scores and their margins, and then counted how often each setting was beaten. A **top pick** is the highest-scoring setting within a budget.

*Code: [section 6]({{ '/cursorbench-kit/cursorbench-analysis.html' | relative_url }}#6-which-settings-to-use-skip-or-avoid) and [section 7]({{ '/cursorbench-kit/cursorbench-analysis.html' | relative_url }}#7-best-choice-at-each-budget).*

### Step 5. Check that the method works

I also wanted to test the method somewhere the answer is known. Terminal-Bench 2 has public task-by-task results, so I split its tasks into two random halves and measured the gap between two agents on each half. If my margins are right, the two gaps should agree within the margin about 95% of the time.

Across 595 pairs of agents and 200 random splits, they agreed **94%** of the time. This tells me that the method is sound, but it does not prove that CursorBench behaves like Terminal-Bench 2.

*Code: [section 3]({{ '/cursorbench-kit/cursorbench-analysis.html' | relative_url }}#3-where-the-noise-settings-come-from).*

### What I assumed

**Table 5. Assumptions**

| I assumed | Why | If I am wrong |
|---|---|---|
| CursorBench has about 200 tasks with 5 attempts each | Inferred from the published scores | Fewer tasks would mean wider margins |
| Every task is marked pass or fail | Cursor reports "accuracy" but does not publish its marking scheme | Partial credit would make my margins too wide, and the size estimate in step 2 would not hold |
| Luck works the same way as on similar benchmarks | Both are long coding tasks attempted by AI agents | Margins could be somewhat wider or narrower (Table 6) |
| Every model did the same tasks | All the scores share one leaderboard | Margins on gaps would grow to nearly ±8 points |
| Tasks are independent of each other | I have no way to check this | Many similar tasks from one codebase would act like a smaller benchmark |
| Published costs are accurate | They are averages, uncertain by roughly 15% | Little changes: all 11 exclusions hold if I only count rivals that are at least 15% cheaper |

### Where I might be most wrong

I changed one assumption at a time and counted how many of the 11 exclusions survived. The last row sets several against me at once.

**Table 6. How much each assumption matters**

| Change | Typical margin on a gap | Exclusions that hold | Ember to Sol still clear? | Sol to Astra Extra High still clear? |
|---|---|---|---|---|
| **Base case** | **±5.2** | **11 of 11** | **Yes** | **Yes** |
| Smaller benchmark (110 tasks × 4) | ±7.2 | 10 | Yes | No |
| Larger benchmark (400 tasks × 5) | ±3.7 | 11 | Yes | Yes |
| Fewer attempts (200 tasks × 3) | ±5.6 | 11 | Yes | Yes |
| Rerun share of 0.30 | ±5.3 | 11 | Yes | Yes |
| Rerun share of 0.60 | ±4.9 | 11 | Yes | Yes |
| Overlap of 0.50 | ±5.9 | 11 | Yes | Yes |
| Overlap of 0.80 | ±4.3 | 11 | Yes | Yes |
| Models did different tasks | ±7.9 | 8 | Yes | No |
| Small benchmark, rerun share 0.60, and overlap 0.50 together | ±7.7 | 9 | Yes | No |

In order of how much they concern me:

1. **The size of the benchmark.** This is the input I am least certain about, and it has a large effect. The exclusions are fairly robust to it, however. Fable 5.2 at Max would no longer be clearly beaten below about 125 tasks, but the other Fable settings, Sol at Low, and Neon at Low hold down to somewhere between 65 and 94 tasks. The Grok 4.7 exclusions would hold with as few as 22.
2. **Bias in the marking.** Cursor uses AI graders and does not publish an error rate. My margins cover luck, but they do not cover a grader that consistently prefers one model's style. A tilt of 1 to 4 points against Fable 5.2 would be enough to overturn its exclusions, while overturning those for Grok 4.7 would take more than 10.
3. **Reliance on one model's scores.** Opus 5.6 was released on December 21, so its scores are the newest and the least corroborated. Without them, Fable 5.2 at Low is no longer clearly beaten.

*Code: [section 6]({{ '/cursorbench-kit/cursorbench-analysis.html' | relative_url }}#do-the-avoid-verdicts-hold-up).*

## How to reproduce this

Everything here can be rerun from this repository.

| File | What it is |
|---|---|
| [`cursorbench-analysis.Rmd`]({{ '/cursorbench-kit/cursorbench-analysis.Rmd' | relative_url }}) | Code in R Markdown |
| [Knitted analysis]({{ '/cursorbench-kit/cursorbench-analysis.html' | relative_url }}) | The same analysis as a readable page |
| [`cursorbench41.csv`]({{ '/cursorbench-kit/cursorbench41.csv' | relative_url }}) | Published scores and costs for 105 settings of 22 models |
| [`terminal_bench_counts.csv`]({{ '/cursorbench-kit/terminal_bench_counts.csv' | relative_url }}) | Passes per task for 38 agents, used to measure luck |
| [`deepswe_runs.csv`]({{ '/cursorbench-kit/deepswe_runs.csv' | relative_url }}) | Run-to-run spread for 70 configurations, used as a cross-check |
| [Figure 1]({{ '/assets/cursorbench-use-or-avoid.png' | relative_url }}) | Verdict for every setting |
| [Figure 2]({{ '/assets/cursorbench-all-error-bars.png' | relative_url }}) | Error bars for every setting |
| [Figure 3]({{ '/assets/cursorbench-cost-vs-score.png' | relative_url }}) | Performance versus cost |

First, install the packages in R:

```r
install.packages(c("ggplot2", "ggrepel", "MASS", "knitr", "rmarkdown"))
```

Then open `cursorbench-kit/cursorbench-analysis.Rmd` in RStudio and click **Knit**, or run this from the `cursorbench-kit` folder (outside RStudio, you will also need [pandoc](https://pandoc.org/installing.html)):

```r
rmarkdown::render("cursorbench-analysis.Rmd")
```

If you disagree with my assumptions, you can change the benchmark size, rerun share, overlap, and list of models in section 1 of the file. The data covers 15 more models than I compare here.

## Evidence

[![Seven small charts, one per model, showing score against cost with error bars for each power setting]({{ '/assets/cursorbench-all-error-bars.png' | relative_url }})]({{ '/assets/cursorbench-all-error-bars.png' | relative_url }})

*Figure 2. Error bars for every setting.*

[![Score against average cost per task for seven models, with the best score available at each budget marked]({{ '/assets/cursorbench-cost-vs-score.png' | relative_url }})]({{ '/assets/cursorbench-cost-vs-score.png' | relative_url }})

*Figure 3. Performance versus cost, with all of the models together.*

The bars in both figures are sized for comparing two models, so they are narrower than the intervals in Table 7. If two bars do not overlap vertically, the gap is larger than its margin of error.

<details markdown="1">
<summary>Table 7. All 33 settings, with intervals and verdicts</summary>


| Model | Setting | Score | 95% interval | Cautious interval | Cost per task | Verdict | Stronger option at the same price or less |
|---|---|---|---|---|---|---|---|
| Muse Ember 1.1 | Low | 38.6% | 33.0–44.2 | 31.0–46.2 | \$0.02 | Worth using |  |
| Muse Ember 1.1 | Medium | 42.5% | 36.9–48.1 | 34.8–50.2 | \$0.03 | Worth using |  |
| Muse Ember 1.1 | High | 45.8% | 40.1–51.5 | 38.0–53.6 | \$0.04 | Worth using |  |
| Muse Ember 1.1 | Extra High | 46.2% | 40.5–51.9 | 38.4–54.0 | \$0.05 | Worth using |  |
| Muse Ember 1.1 | Max | 47.1% | 41.4–52.8 | 39.3–54.9 | \$0.06 | Worth using |  |
| GPT-6.2 Sol | Low | 38.4% | 32.8–44.0 | 30.8–46.0 | \$0.36 | Avoid | Ember 1.1 Max (+8.7, \$0.06) |
| GPT-6.2 Sol | Medium | 50.5% | 44.8–56.2 | 42.7–58.3 | \$0.79 | Worth using |  |
| GPT-6.2 Sol | High | 53.0% | 47.3–58.7 | 45.2–60.8 | \$1.06 | Worth using |  |
| GPT-6.2 Sol | Extra High | 53.8% | 48.1–59.5 | 46.0–61.6 | \$1.23 | Worth using |  |
| GPT-6.2 Sol | Max | 57.3% | 51.6–63.0 | 49.6–65.0 | \$1.67 | Worth using |  |
| Claude Opus 5.6 | Low | 58.9% | 53.3–64.5 | 51.2–66.6 | \$2.27 | Worth using |  |
| Claude Opus 5.6 | Medium | 58.6% | 53.0–64.2 | 50.9–66.3 | \$2.56 | Toss-up | Opus 5.6 Low (+0.3, \$2.27) |
| Claude Opus 5.6 | High | 61.0% | 55.4–66.6 | 53.4–68.6 | \$3.25 | Worth using |  |
| Claude Opus 5.6 | Extra High | 60.9% | 55.3–66.5 | 53.3–68.5 | \$4.62 | Skip | Astra High (+1.2, \$4.27) |
| Claude Opus 5.6 | Max | 63.9% | 58.4–69.4 | 56.4–71.4 | \$15.62 | Skip | Astra Max (+3.8, \$11.36) |
| GPT-6.3 Astra | Low | 44.5% | 38.8–50.2 | 36.7–52.3 | \$0.71 | Skip | Ember 1.1 Max (+2.6, \$0.06) |
| GPT-6.3 Astra | Medium | 56.5% | 50.8–62.2 | 48.7–64.3 | \$1.86 | Toss-up | Sol Max (+0.8, \$1.67) |
| GPT-6.3 Astra | High | 62.1% | 56.6–67.6 | 54.5–69.7 | \$4.27 | Worth using |  |
| GPT-6.3 Astra | Extra High | 64.4% | 58.9–69.9 | 56.9–71.9 | \$6.49 | Worth using |  |
| GPT-6.3 Astra | Max | 67.7% | 62.4–73.0 | 60.4–75.0 | \$11.36 | Worth using |  |
| Gemini Neon | Low | 45.5% | 39.8–51.2 | 37.7–53.3 | \$1.26 | Avoid | Sol Extra High (+8.3, \$1.23) |
| Gemini Neon | Medium | 57.7% | 52.1–63.3 | 50.0–65.4 | \$3.07 | Skip | Opus 5.6 Low (+1.2, \$2.27) |
| Gemini Neon | High | 63.7% | 58.2–69.2 | 56.2–71.2 | \$6.54 | Toss-up | Astra Extra High (+0.7, \$6.49) |
| Gemini Neon | Extra High | 65.4% | 60.0–70.8 | 58.0–72.8 | \$10.67 | Worth using |  |
| Claude Fable 5.2 | Low | 53.4% | 47.7–59.1 | 45.6–61.2 | \$4.26 | Avoid | Opus 5.6 High (+7.6, \$3.25) |
| Claude Fable 5.2 | Medium | 54.2% | 48.5–59.9 | 46.4–62.0 | \$5.01 | Avoid | Astra High (+7.9, \$4.27) |
| Claude Fable 5.2 | High | 56.5% | 50.8–62.2 | 48.7–64.3 | \$10.51 | Avoid | Astra Extra High (+7.9, \$6.49) |
| Claude Fable 5.2 | Extra High | 58.8% | 53.2–64.4 | 51.1–66.5 | \$17.84 | Avoid | Astra Max (+8.9, \$11.36) |
| Claude Fable 5.2 | Max | 61.3% | 55.7–66.9 | 53.7–68.9 | \$48.11 | Avoid | Astra Max (+6.4, \$11.36) |
| Grok 4.7 | Low | 31.5% | 26.2–36.8 | 24.2–38.8 | \$2.73 | Avoid | Opus 5.6 Low (+27.4, \$2.27) |
| Grok 4.7 | Medium | 42.5% | 36.9–48.1 | 34.8–50.2 | \$5.52 | Avoid | Astra High (+19.6, \$4.27) |
| Grok 4.7 | High | 46.0% | 40.3–51.7 | 38.2–53.8 | \$6.88 | Avoid | Astra Extra High (+18.4, \$6.49) |
| Grok 4.7 | Extra High | 48.6% | 42.9–54.3 | 40.8–56.4 | \$10.19 | Avoid | Astra Extra High (+15.8, \$6.49) |

The 95% interval assumes 200 tasks with 5 attempts each, and the cautious interval assumes 110 tasks with 4 attempts each. The last column gives the rival's lead in points and its cost.

</details>

Ember is marked "worth using" at every setting because nothing cheaper beats it. In practice, I would just use Max, since the lower settings save at most four cents per task.

**Table 8. Comparing models at the same setting name**

| Setting | Leader | Too close to separate from the leader | Clearly behind |
|---|---|---|---|
| Low | Opus 5.6 (58.9%) | None | Fable 5.2, Neon, Astra, Ember, Sol, Grok 4.7 |
| Medium | Opus 5.6 (58.6%) | Neon, Astra, Fable 5.2 | Sol, Ember, Grok 4.7 |
| High | Neon (63.7%) | Astra, Opus 5.6 | Fable 5.2, Sol, Grok 4.7, Ember |
| Extra High | Neon (65.4%) | Astra, Opus 5.6 | Fable 5.2, Sol, Grok 4.7, Ember |
| Max | Astra (67.7%) | Opus 5.6 | Fable 5.2, Sol, Ember |

This table ignores cost, and setting names mean different things at different vendors, so I would use Table 1 to choose a model. Cursor lists no Max setting for Neon or Grok 4.7.

## What this does not cover

- **Your own work.** The scores come from Cursor's tasks, many of them from its own codebase, run inside Cursor's agent.
- **Speed.** I did not look at response time.
- **Subscription pricing.** Costs use list prices per token, so a flat-rate plan changes the comparison.
- **Amazon Ergo.** I wanted to include it, but I found no CursorBench score for it. A rough estimate from another benchmark, FrontierCode-AA 2.0, is about 45% (range 32–57), which is too uncertain to support a recommendation.

## Data and sources

The 4.1 scores come from search-index extracts of Cursor's page and a full 95-row copy dated December 19. The only copy of Cursor's page I could open directly was the retired 4.0 version.

Cursor is owned by SpaceX, which also makes Grok. The acquisition [closed in August 2026](https://qz.com/how-cursor-became-grok-build-at-spacex-and-openai-reversed-its-cutoff-in-a-timeline), and the Cursor app was renamed Grok Build in November.

- [CursorBench leaderboard](https://cursor.com/cursorbench) and [methodology post](https://cursor.com/blog/cursorbench) (Cursor)
- [Composer 2 technical report](https://arxiv.org/html/2603.24477v2), which describes averaging over multiple attempts (Cursor)
- [Full 4.1 table and FrontierCode-AA 2.0 scores](https://whichmodel.net/coding.html) (Which Model)
- [CursorBench 4.1 tracker](https://benchlm.ai/benchmarks/cursorbench) (BenchLM)
- [Opus 5.6 launch results](https://llm-stats.com/blog/research/claude-opus-5-6-sonnet-5-6-launch) (LLM Stats)
- [Terminal-Bench 2 per-attempt results](https://github.com/prime-radiant-inc/terminal-bench-analysis) (Prime Radiant)
- [DeepSWE paper](https://arxiv.org/abs/2607.07946) and [leaderboard data](https://github.com/lprhodes/deepswe-tracker)
