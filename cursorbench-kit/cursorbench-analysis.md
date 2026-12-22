---
layout: default
title: CursorBench analysis
description: Code, intermediate results, and figures for the CursorBench 4.1 error-bar note.
wide: true
---

[Research note]({{ '/cursorbench.html' | relative_url }})

CursorBench 4.1: error bars, verdicts, and figures for every setting
================

This file reproduces every number and figure in the research note. Keep
it in the same folder as these three data files, then click **Knit** in
RStudio:

- `cursorbench41.csv`: published scores and costs (105 settings, 22
  models)
- `terminal_bench_counts.csv`: passes per task for 38 agents, used to
  measure noise
- `deepswe_runs.csv`: run-to-run spread for 70 configurations, used as a
  cross-check

Packages:
`install.packages(c("ggplot2", "ggrepel", "MASS", "knitr", "rmarkdown"))`

## 1. Assumptions to change

``` r
N_TASKS <- 200     # tasks in the benchmark (not published by Cursor)
N_RUNS  <- 5       # runs per task (not published by Cursor)
N_TASKS_CONS <- 110  # conservative design, similar to other public benchmarks
N_RUNS_CONS  <- 4

W      <- 0.40     # share of variance that comes from reruns
R_SAME <- 0.75     # shared task difficulty: two settings of one model
R_DIFF <- 0.65     # shared task difficulty: two different models

# Models to compare. Edit this list to use any of the 22 models in the file.
MODELS <- c("Muse Ember 1.1", "GPT-6.2 Sol", "Claude Opus 5.6", "GPT-6.3 Astra",
            "Gemini Neon", "Claude Fable 5.2", "Grok 4.7")
SETTINGS <- c("Low", "Medium", "High", "Extra High", "Max")
```

## 2. Load the scores

``` r
all_scores <- read.csv("cursorbench41.csv", stringsAsFactors = FALSE)
d <- subset(all_scores, model %in% MODELS & setting %in% SETTINGS)
d$model   <- factor(d$model, levels = MODELS)
d$setting <- factor(d$setting, levels = SETTINGS)
d <- d[order(d$model, d$setting), ]
rownames(d) <- NULL
# Short names for labels, falling back to the full name if two would clash
short <- sub("^(Claude|Gemini|Muse|GPT-[0-9.]+) ", "", MODELS)
short <- ifelse(short %in% short[duplicated(short)], MODELS, short)
d$label <- paste(short[as.integer(d$model)], d$setting)
nrow(d)
```

    ## [1] 33

## 3. Where the noise settings come from

`W` is the share of score variance caused by rerunning the same tasks.
`R_SAME` and `R_DIFF` describe how strongly two agents agree on which
tasks are hard. All three are measured on Terminal-Bench 2, where
per-task results are public.

``` r
tb <- read.csv("terminal_bench_counts.csv", stringsAsFactors = FALSE)
tb$rate   <- tb$passes / tb$runs
tb$within <- tb$runs / (tb$runs - 1) * tb$rate * (1 - tb$rate)

agents  <- split(tb, tb$submission)
p_bar   <- sapply(agents, function(a) mean(a$rate))
within  <- sapply(agents, function(a) mean(a$within))
total   <- p_bar * (1 - p_bar)
between <- total - within

w_terminal <- sum(within) / sum(total)

pair_r <- function(i, j) {
  m <- merge(agents[[i]][, c("task", "rate")], agents[[j]][, c("task", "rate")], by = "task")
  cv <- mean(m$rate.x * m$rate.y) - mean(m$rate.x) * mean(m$rate.y)
  cv / sqrt(between[i] * between[j])
}
pairs <- t(combn(length(agents), 2))
info  <- t(sapply(agents, function(a) c(a$model[1], a$lab[1])))
r_all <- mapply(pair_r, pairs[, 1], pairs[, 2])
mixed <- info[, 2] == "mixed"
ok    <- !mixed[pairs[, 1]] & !mixed[pairs[, 2]]
same_model <- info[pairs[, 1], 1] == info[pairs[, 2], 1]
same_lab   <- info[pairs[, 1], 2] == info[pairs[, 2], 2]

# Cross-check of W on DeepSWE, recovered from its published run-to-run intervals
ds <- subset(read.csv("deepswe_runs.csv"), pass_rate >= 0.40 & pass_rate <= 0.80)
run_var   <- (ds$ci_half_width / 1.96)^2 * ds$n_runs * ds$n_tasks
w_deepswe <- sum(run_var) / sum(ds$pass_rate * (1 - ds$pass_rate))

knitr::kable(data.frame(
  Quantity = c("W, Terminal-Bench 2", "W, DeepSWE",
               "r, same model", "r, different labs"),
  Estimate = round(c(w_terminal, w_deepswe,
                     median(r_all[ok & same_model]), median(r_all[ok & !same_lab])), 2),
  Based_on = c(paste(length(agents), "agents"), paste(nrow(ds), "configurations"),
               paste(sum(ok & same_model), "pairs"), paste(sum(ok & !same_lab), "pairs"))))
```

| Quantity            | Estimate | Based_on          |
|:--------------------|---------:|:------------------|
| W, Terminal-Bench 2 |     0.36 | 38 agents         |
| W, DeepSWE          |     0.48 | 58 configurations |
| r, same model       |     0.74 | 60 pairs          |
| r, different labs   |     0.65 | 472 pairs         |

The same-model figure compares one model in different agent tools. Two
settings of one model in the *same* tool may agree even more, which
would make same-model margins slightly too wide.

## 4. How big is the benchmark?

If grading is pass/fail and every setting gets the same number of
attempts, each score must equal a whole number of passes divided by
total attempts. This finds the smallest totals that can produce every
published score.

``` r
scores10 <- unique(round(all_scores$score_pct * 10))
fits_all <- function(m) {
  k <- 0:m
  possible <- unique(floor(1000 * k / m + 0.5 + 1e-9))   # rounds halves up
  all(scores10 %in% possible)
}
totals <- 300:1100
head(totals[sapply(totals, fits_all)], 5)
```

    ## [1]  962  992  994  998 1000

## 5. Error bars for every setting

``` r
p <- d$score_pct / 100
v <- p * (1 - p)

cov_matrix <- function(n_tasks, n_runs) {
  r <- ifelse(outer(d$model, d$model, "=="), R_SAME, R_DIFF)
  C <- r * (1 - W) * sqrt(outer(v, v))
  diag(C) <- v * (1 - W + W / n_runs)
  C / n_tasks
}
gap_margin <- function(C) 196 * sqrt(pmax(outer(diag(C), diag(C), "+") - 2 * C, 0))

C_main <- cov_matrix(N_TASKS, N_RUNS)
C_cons <- cov_matrix(N_TASKS_CONS, N_RUNS_CONS)
M_main <- gap_margin(C_main)      # 95% margin for each pair of settings
M_cons <- gap_margin(C_cons)

d$rerun_margin <- 196 * sqrt(v * W / (N_TASKS * N_RUNS))
d$margin       <- 196 * sqrt(diag(C_main))
d$margin_cons  <- 196 * sqrt(diag(C_cons))
d$low  <- d$score_pct - d$margin
d$high <- d$score_pct + d$margin

# Comparison bars for the figures. If two bars do not overlap, the gap between
# two different models is larger than its 95% margin.
d$compare_bar <- 196 / sqrt(2) *
  sqrt(v * ((1 - W) * (1 - R_DIFF) + W / N_RUNS) / N_TASKS)

knitr::kable(data.frame(
  Model = d$model, Setting = d$setting, Score = d$score_pct,
  Interval = sprintf("%.1f to %.1f", d$low, d$high),
  Conservative = sprintf("%.1f to %.1f", d$score_pct - d$margin_cons, d$score_pct + d$margin_cons),
  Rerun_only = sprintf("+/- %.1f", d$rerun_margin),
  Cost = sprintf("$%.2f", d$cost_usd)))
```

| Model            | Setting    | Score | Interval     | Conservative | Rerun_only | Cost    |
|:-----------------|:-----------|------:|:-------------|:-------------|:-----------|:--------|
| Muse Ember 1.1   | Low        |  38.6 | 33.0 to 44.2 | 31.0 to 46.2 | +/- 1.9    | \$0.02  |
| Muse Ember 1.1   | Medium     |  42.5 | 36.9 to 48.1 | 34.8 to 50.2 | +/- 1.9    | \$0.03  |
| Muse Ember 1.1   | High       |  45.8 | 40.1 to 51.5 | 38.0 to 53.6 | +/- 2.0    | \$0.04  |
| Muse Ember 1.1   | Extra High |  46.2 | 40.5 to 51.9 | 38.4 to 54.0 | +/- 2.0    | \$0.05  |
| Muse Ember 1.1   | Max        |  47.1 | 41.4 to 52.8 | 39.3 to 54.9 | +/- 2.0    | \$0.06  |
| GPT-6.2 Sol      | Low        |  38.4 | 32.8 to 44.0 | 30.8 to 46.0 | +/- 1.9    | \$0.36  |
| GPT-6.2 Sol      | Medium     |  50.5 | 44.8 to 56.2 | 42.7 to 58.3 | +/- 2.0    | \$0.79  |
| GPT-6.2 Sol      | High       |  53.0 | 47.3 to 58.7 | 45.2 to 60.8 | +/- 2.0    | \$1.06  |
| GPT-6.2 Sol      | Extra High |  53.8 | 48.1 to 59.5 | 46.0 to 61.6 | +/- 2.0    | \$1.23  |
| GPT-6.2 Sol      | Max        |  57.3 | 51.6 to 63.0 | 49.6 to 65.0 | +/- 1.9    | \$1.67  |
| Claude Opus 5.6  | Low        |  58.9 | 53.3 to 64.5 | 51.2 to 66.6 | +/- 1.9    | \$2.27  |
| Claude Opus 5.6  | Medium     |  58.6 | 53.0 to 64.2 | 50.9 to 66.3 | +/- 1.9    | \$2.56  |
| Claude Opus 5.6  | High       |  61.0 | 55.4 to 66.6 | 53.4 to 68.6 | +/- 1.9    | \$3.25  |
| Claude Opus 5.6  | Extra High |  60.9 | 55.3 to 66.5 | 53.3 to 68.5 | +/- 1.9    | \$4.62  |
| Claude Opus 5.6  | Max        |  63.9 | 58.4 to 69.4 | 56.4 to 71.4 | +/- 1.9    | \$15.62 |
| GPT-6.3 Astra    | Low        |  44.5 | 38.8 to 50.2 | 36.7 to 52.3 | +/- 1.9    | \$0.71  |
| GPT-6.3 Astra    | Medium     |  56.5 | 50.8 to 62.2 | 48.7 to 64.3 | +/- 1.9    | \$1.86  |
| GPT-6.3 Astra    | High       |  62.1 | 56.6 to 67.6 | 54.5 to 69.7 | +/- 1.9    | \$4.27  |
| GPT-6.3 Astra    | Extra High |  64.4 | 58.9 to 69.9 | 56.9 to 71.9 | +/- 1.9    | \$6.49  |
| GPT-6.3 Astra    | Max        |  67.7 | 62.4 to 73.0 | 60.4 to 75.0 | +/- 1.8    | \$11.36 |
| Gemini Neon      | Low        |  45.5 | 39.8 to 51.2 | 37.7 to 53.3 | +/- 2.0    | \$1.26  |
| Gemini Neon      | Medium     |  57.7 | 52.1 to 63.3 | 50.0 to 65.4 | +/- 1.9    | \$3.07  |
| Gemini Neon      | High       |  63.7 | 58.2 to 69.2 | 56.2 to 71.2 | +/- 1.9    | \$6.54  |
| Gemini Neon      | Extra High |  65.4 | 60.0 to 70.8 | 58.0 to 72.8 | +/- 1.9    | \$10.67 |
| Claude Fable 5.2 | Low        |  53.4 | 47.7 to 59.1 | 45.6 to 61.2 | +/- 2.0    | \$4.26  |
| Claude Fable 5.2 | Medium     |  54.2 | 48.5 to 59.9 | 46.4 to 62.0 | +/- 2.0    | \$5.01  |
| Claude Fable 5.2 | High       |  56.5 | 50.8 to 62.2 | 48.7 to 64.3 | +/- 1.9    | \$10.51 |
| Claude Fable 5.2 | Extra High |  58.8 | 53.2 to 64.4 | 51.1 to 66.5 | +/- 1.9    | \$17.84 |
| Claude Fable 5.2 | Max        |  61.3 | 55.7 to 66.9 | 53.7 to 68.9 | +/- 1.9    | \$48.11 |
| Grok 4.7         | Low        |  31.5 | 26.2 to 36.8 | 24.2 to 38.8 | +/- 1.8    | \$2.73  |
| Grok 4.7         | Medium     |  42.5 | 36.9 to 48.1 | 34.8 to 50.2 | +/- 1.9    | \$5.52  |
| Grok 4.7         | High       |  46.0 | 40.3 to 51.7 | 38.2 to 53.8 | +/- 2.0    | \$6.88  |
| Grok 4.7         | Extra High |  48.6 | 42.9 to 54.3 | 40.8 to 56.4 | +/- 2.0    | \$10.19 |

## 6. Which settings to use, skip, or avoid

For each setting, look at everything that costs the same or less:

- **Avoid:** one of those scores higher by more than the 95% margin.
- **Skip:** probably beaten (at least a 75% chance that something no
  more expensive is better), but not proven.
- **Toss-up:** a 50% to 75% chance.
- **Worth using:** less than a 50% chance.

``` r
set.seed(7)
draws <- MASS::mvrnorm(200000, mu = p, Sigma = C_main)   # plausible true scores
gap   <- outer(d$score_pct, d$score_pct, "-")            # row minus column

verdict_for <- function(i) {
  rivals <- setdiff(which(d$cost_usd <= d$cost_usd[i]), i)
  if (length(rivals) == 0)
    return(data.frame(chance_beaten = 0, clear = FALSE, clear_cons = FALSE, rival = NA))
  data.frame(
    chance_beaten = mean(apply(draws[, rivals, drop = FALSE], 1, max) > draws[, i]),
    clear      = any(gap[rivals, i] > M_main[rivals, i]),
    clear_cons = any(gap[rivals, i] > M_cons[rivals, i]),
    rival      = rivals[which.max(d$score_pct[rivals])])
}
d <- cbind(d, do.call(rbind, lapply(seq_len(nrow(d)), verdict_for)))

LEVELS <- c("Worth using", "Toss-up", "Skip", "Avoid")
d$verdict <- factor(ifelse(d$clear, "Avoid",
                    ifelse(d$chance_beaten >= 0.75, "Skip",
                    ifelse(d$chance_beaten >= 0.50, "Toss-up", "Worth using"))), LEVELS)

d$rival_label <- d$label[d$rival]
d$rival_gain  <- d$score_pct[d$rival] - d$score_pct
d$rival_cost  <- d$cost_usd[d$rival]

knitr::kable(data.frame(
  Model = d$model, Setting = d$setting, Score = d$score_pct,
  Cost = sprintf("$%.2f", d$cost_usd), Verdict = d$verdict,
  Chance_beaten = sprintf("%.0f%%", 100 * d$chance_beaten),
  Better_option = ifelse(d$verdict == "Worth using", "",
    sprintf("%s (%+.1f pts, $%.2f)", d$rival_label, d$rival_gain, d$rival_cost)),
  Holds_if_conservative = ifelse(d$verdict == "Avoid", ifelse(d$clear_cons, "yes", "no"), "")))
```

| Model | Setting | Score | Cost | Verdict | Chance_beaten | Better_option | Holds_if_conservative |
|:---|:---|---:|:---|:---|:---|:---|:---|
| Muse Ember 1.1 | Low | 38.6 | \$0.02 | Worth using | 0% |  |  |
| Muse Ember 1.1 | Medium | 42.5 | \$0.03 | Worth using | 5% |  |  |
| Muse Ember 1.1 | High | 45.8 | \$0.04 | Worth using | 8% |  |  |
| Muse Ember 1.1 | Extra High | 46.2 | \$0.05 | Worth using | 45% |  |  |
| Muse Ember 1.1 | Max | 47.1 | \$0.06 | Worth using | 48% |  |  |
| GPT-6.2 Sol | Low | 38.4 | \$0.36 | Avoid | 100% | Ember 1.1 Max (+8.7 pts, \$0.06) | yes |
| GPT-6.2 Sol | Medium | 50.5 | \$0.79 | Worth using | 15% |  |  |
| GPT-6.2 Sol | High | 53.0 | \$1.06 | Worth using | 16% |  |  |
| GPT-6.2 Sol | Extra High | 53.8 | \$1.23 | Worth using | 39% |  |  |
| GPT-6.2 Sol | Max | 57.3 | \$1.67 | Worth using | 9% |  |  |
| Claude Opus 5.6 | Low | 58.9 | \$2.27 | Worth using | 36% |  |  |
| Claude Opus 5.6 | Medium | 58.6 | \$2.56 | Toss-up | 66% | Opus 5.6 Low (+0.3 pts, \$2.27) |  |
| Claude Opus 5.6 | High | 61.0 | \$3.25 | Worth using | 35% |  |  |
| Claude Opus 5.6 | Extra High | 60.9 | \$4.62 | Skip | 80% | Astra High (+1.2 pts, \$4.27) |  |
| Claude Opus 5.6 | Max | 63.9 | \$15.62 | Skip | 96% | Astra Max (+3.8 pts, \$11.36) |  |
| GPT-6.3 Astra | Low | 44.5 | \$0.71 | Skip | 92% | Ember 1.1 Max (+2.6 pts, \$0.06) |  |
| GPT-6.3 Astra | Medium | 56.5 | \$1.86 | Toss-up | 64% | Sol Max (+0.8 pts, \$1.67) |  |
| GPT-6.3 Astra | High | 62.1 | \$4.27 | Worth using | 39% |  |  |
| GPT-6.3 Astra | Extra High | 64.4 | \$6.49 | Worth using | 26% |  |  |
| GPT-6.3 Astra | Max | 67.7 | \$11.36 | Worth using | 24% |  |  |
| Gemini Neon | Low | 45.5 | \$1.26 | Avoid | 100% | Sol Extra High (+8.3 pts, \$1.23) | yes |
| Gemini Neon | Medium | 57.7 | \$3.07 | Skip | 83% | Opus 5.6 Low (+1.2 pts, \$2.27) |  |
| Gemini Neon | High | 63.7 | \$6.54 | Toss-up | 66% | Astra Extra High (+0.7 pts, \$6.49) |  |
| Gemini Neon | Extra High | 65.4 | \$10.67 | Worth using | 47% |  |  |
| Claude Fable 5.2 | Low | 53.4 | \$4.26 | Avoid | 100% | Opus 5.6 High (+7.6 pts, \$3.25) | yes |
| Claude Fable 5.2 | Medium | 54.2 | \$5.01 | Avoid | 100% | Astra High (+7.9 pts, \$4.27) | yes |
| Claude Fable 5.2 | High | 56.5 | \$10.51 | Avoid | 100% | Astra Extra High (+7.9 pts, \$6.49) | yes |
| Claude Fable 5.2 | Extra High | 58.8 | \$17.84 | Avoid | 100% | Astra Max (+8.9 pts, \$11.36) | yes |
| Claude Fable 5.2 | Max | 61.3 | \$48.11 | Avoid | 100% | Astra Max (+6.4 pts, \$11.36) | no |
| Grok 4.7 | Low | 31.5 | \$2.73 | Avoid | 100% | Opus 5.6 Low (+27.4 pts, \$2.27) | yes |
| Grok 4.7 | Medium | 42.5 | \$5.52 | Avoid | 100% | Astra High (+19.6 pts, \$4.27) | yes |
| Grok 4.7 | High | 46.0 | \$6.88 | Avoid | 100% | Astra Extra High (+18.4 pts, \$6.49) | yes |
| Grok 4.7 | Extra High | 48.6 | \$10.19 | Avoid | 100% | Astra Extra High (+15.8 pts, \$6.49) | yes |

### Do the “Avoid” verdicts hold up?

Each column repeats the test under one changed assumption. “15% cheaper”
only counts rivals that cost at least 15% less.

``` r
avoid_test <- function(n_tasks = N_TASKS, n_runs = N_RUNS, w = W, r_diff = R_DIFF,
                       price = 1, drop = NULL) {
  r <- ifelse(outer(d$model, d$model, "=="), max(R_SAME, r_diff), r_diff)
  C <- r * (1 - w) * sqrt(outer(v, v))
  diag(C) <- v * (1 - w + w / n_runs)
  M <- gap_margin(C / n_tasks)
  sapply(seq_len(nrow(d)), function(i) {
    j <- setdiff(which(d$cost_usd <= price * d$cost_usd[i] & !(d$model %in% drop)), i)
    any(gap[j, i] > M[j, i])
  })
}
checks <- data.frame(
  Setting      = d$label,
  Base         = avoid_test(),
  Small_bench  = avoid_test(N_TASKS_CONS, N_RUNS_CONS),
  Cheaper_15   = avoid_test(price = 0.85),
  Low_overlap  = avoid_test(r_diff = 0.50),
  Noisy_reruns = avoid_test(w = 0.60),
  Without_Opus = avoid_test(drop = "Claude Opus 5.6"))
yes_no <- function(x) ifelse(x, "avoid", "-")
checks[-1] <- lapply(checks[-1], yes_no)
knitr::kable(checks[rowSums(checks[-1] == "avoid") > 0, ], row.names = FALSE)
```

| Setting | Base | Small_bench | Cheaper_15 | Low_overlap | Noisy_reruns | Without_Opus |
|:---|:---|:---|:---|:---|:---|:---|
| Sol Low | avoid | avoid | avoid | avoid | avoid | avoid |
| Neon Low | avoid | avoid | avoid | avoid | avoid | avoid |
| Fable 5.2 Low | avoid | avoid | avoid | avoid | avoid | \- |
| Fable 5.2 Medium | avoid | avoid | avoid | avoid | avoid | avoid |
| Fable 5.2 High | avoid | avoid | avoid | avoid | avoid | avoid |
| Fable 5.2 Extra High | avoid | avoid | avoid | avoid | avoid | avoid |
| Fable 5.2 Max | avoid | \- | avoid | avoid | avoid | avoid |
| Grok 4.7 Low | avoid | avoid | avoid | avoid | avoid | avoid |
| Grok 4.7 Medium | avoid | avoid | avoid | avoid | avoid | avoid |
| Grok 4.7 High | avoid | avoid | avoid | avoid | avoid | avoid |
| Grok 4.7 Extra High | avoid | avoid | avoid | avoid | avoid | avoid |

## 7. Best choice at each budget

The chance that each model (at its best affordable setting) is truly the
best option at or below a given average cost per task.

``` r
budgets <- c(0.10, 1, 2, 4, 7, 12, 50)
best_at <- function(b) {
  j <- which(d$cost_usd <= b)
  w <- j[max.col(draws[, j, drop = FALSE], ties.method = "first")]
  by_model <- sort(table(as.character(d$model[w])) / length(w), decreasing = TRUE)
  by_model <- by_model[by_model >= 0.01]
  top <- j[which.max(d$score_pct[j])]
  data.frame(Budget = sprintf("$%.2f", b), Top_pick = d$label[top],
             Score = d$score_pct[top], Cost = sprintf("$%.2f", d$cost_usd[top]),
             Chance_best = paste(sprintf("%s %.0f%%", names(by_model), 100 * by_model), collapse = ", "))
}
knitr::kable(do.call(rbind, lapply(budgets, best_at)))
```

| Budget | Top_pick | Score | Cost | Chance_best |
|:---|:---|---:|:---|:---|
| \$0.10 | Ember 1.1 Max | 47.1 | \$0.06 | Muse Ember 1.1 100% |
| \$1.00 | Sol Medium | 50.5 | \$0.79 | GPT-6.2 Sol 85%, Muse Ember 1.1 15% |
| \$2.00 | Sol Max | 57.3 | \$1.67 | GPT-6.2 Sol 64%, GPT-6.3 Astra 36% |
| \$4.00 | Opus 5.6 High | 61.0 | \$3.25 | Claude Opus 5.6 88%, Gemini Neon 6%, GPT-6.2 Sol 4%, GPT-6.3 Astra 2% |
| \$7.00 | Astra Extra High | 64.4 | \$6.49 | GPT-6.3 Astra 60%, Gemini Neon 34%, Claude Opus 5.6 7% |
| \$12.00 | Astra Max | 67.7 | \$11.36 | GPT-6.3 Astra 81%, Gemini Neon 19% |
| \$50.00 | Astra Max | 67.7 | \$11.36 | GPT-6.3 Astra 78%, Gemini Neon 18%, Claude Opus 5.6 4% |

## 8. Winners and losers at the same setting name

Setting names are not equivalent across vendors, and costs differ
widely, so treat this as secondary to section 6.

``` r
same_setting <- function(s) {
  j <- which(d$setting == s)
  top <- j[which.max(d$score_pct[j])]
  tied <- setdiff(j[gap[top, j] <= M_main[top, j]], top)
  lost <- setdiff(j, c(top, tied))
  nm <- function(k) if (length(k)) paste(sprintf("%s %.1f", d$model[k], d$score_pct[k]), collapse = ", ") else "none"
  data.frame(Setting = s, Leader = nm(top), Not_distinguishable = nm(tied), Clearly_behind = nm(lost))
}
knitr::kable(do.call(rbind, lapply(SETTINGS, same_setting)))
```

| Setting | Leader | Not_distinguishable | Clearly_behind |
|:---|:---|:---|:---|
| Low | Claude Opus 5.6 58.9 | none | Muse Ember 1.1 38.6, GPT-6.2 Sol 38.4, GPT-6.3 Astra 44.5, Gemini Neon 45.5, Claude Fable 5.2 53.4, Grok 4.7 31.5 |
| Medium | Claude Opus 5.6 58.6 | GPT-6.3 Astra 56.5, Gemini Neon 57.7, Claude Fable 5.2 54.2 | Muse Ember 1.1 42.5, GPT-6.2 Sol 50.5, Grok 4.7 42.5 |
| High | Gemini Neon 63.7 | Claude Opus 5.6 61.0, GPT-6.3 Astra 62.1 | Muse Ember 1.1 45.8, GPT-6.2 Sol 53.0, Claude Fable 5.2 56.5, Grok 4.7 46.0 |
| Extra High | Gemini Neon 65.4 | Claude Opus 5.6 60.9, GPT-6.3 Astra 64.4 | Muse Ember 1.1 46.2, GPT-6.2 Sol 53.8, Claude Fable 5.2 58.8, Grok 4.7 48.6 |
| Max | GPT-6.3 Astra 67.7 | Claude Opus 5.6 63.9 | Muse Ember 1.1 47.1, GPT-6.2 Sol 57.3, Claude Fable 5.2 61.3 |

## 9. Figures

``` r
VERDICT_COLORS <- c("Worth using" = "#1B7F5C", "Toss-up" = "#5B7FA6",
                    "Skip" = "#D98E04", "Avoid" = "#B2182B")
VERDICT_SHAPES <- c("Worth using" = 16, "Toss-up" = 18, "Skip" = 17, "Avoid" = 4)
MODEL_COLORS <- c("Muse Ember 1.1" = "#C2185B", "GPT-6.2 Sol" = "#2E9BD0",
                  "Claude Opus 5.6" = "#D55E00", "GPT-6.3 Astra" = "#0072B2",
                  "Gemini Neon" = "#009E73", "Claude Fable 5.2" = "#8C6BB1",
                  "Grok 4.7" = "#6B6B6B")
missing_colors <- setdiff(MODELS, names(MODEL_COLORS))   # if MODELS was edited
if (length(missing_colors))
  MODEL_COLORS[missing_colors] <- grDevices::hcl.colors(length(missing_colors), "Dark 3")

dollars <- function(x) ifelse(x < 1, sprintf("$%.2f", x), sprintf("$%.0f", x))

# Best score available at each budget
f <- d[order(d$cost_usd, -d$score_pct), ]
f <- f[f$score_pct > c(-Inf, head(cummax(f$score_pct), -1)), ]
d$on_line <- d$label %in% f$label
line <- rbind(f[, c("cost_usd", "score_pct")],
              data.frame(cost_usd = 100, score_pct = max(f$score_pct)))

base_theme <- theme_minimal(base_size = 12) +
  theme(panel.grid.minor = element_blank(), plot.title.position = "plot",
        plot.caption.position = "plot", plot.title = element_text(face = "bold", size = 17),
        plot.subtitle = element_text(color = "grey30", lineheight = 1.15),
        plot.caption = element_text(color = "grey40", hjust = 0, lineheight = 1.2),
        plot.background = element_rect(fill = "white", color = NA))
```

### Figure 1. Which settings to use and avoid

``` r
g <- d
g$model <- factor(g$model, levels = rev(MODELS))
g$alt <- ifelse(g$verdict == "Worth using", "",
                sprintf("%s: %+.1f pts, $%.2f", g$rival_label, g$rival_gain, g$rival_cost))

# Mark the highest-scoring setting within each budget
pick_budgets <- c("up to $0.10" = 0.10, "up to $2" = 2, "up to $4" = 4,
                  "up to $7" = 7, "at any budget" = Inf)
g$pick <- FALSE
for (b in names(pick_budgets)) {
  j <- which(g$cost_usd <= pick_budgets[[b]])
  if (!length(j)) next
  top <- j[which.max(g$score_pct[j])]
  if (!g$pick[top]) g$alt[top] <- paste("Highest score", b)
  g$pick[top] <- TRUE
}
g$heading <- ifelse(g$pick, "TOP PICK", as.character(g$verdict))

ggplot(g, aes(setting, model)) +
  geom_tile(aes(fill = verdict, alpha = pick), width = 0.96, height = 0.92) +
  geom_tile(aes(color = verdict), fill = NA, width = 0.96, height = 0.92,
            linewidth = 0.6, show.legend = FALSE) +
  geom_text(aes(label = heading, color = verdict), fontface = "bold", size = 4.3,
            nudge_y = 0.24, show.legend = FALSE) +
  scale_alpha_manual(values = c("FALSE" = 0.13, "TRUE" = 0.42), guide = "none") +
  geom_text(aes(label = sprintf("%.1f%%  at  $%.2f", score_pct, cost_usd)), size = 3.9, nudge_y = 0) +
  geom_text(aes(label = alt), size = 3.15, color = "grey25", nudge_y = -0.25) +
  scale_fill_manual(values = VERDICT_COLORS, drop = FALSE, guide = "none") +
  scale_color_manual(values = VERDICT_COLORS, drop = FALSE) +
  scale_x_discrete(position = "top", drop = FALSE) +
  labs(title = "Which model settings to use, and which to avoid",
       subtitle = "Each box shows the CursorBench 4.1 score and average cost per task.\nFor settings that are not green, the bottom line names a stronger option that costs the same or less.",
       x = NULL, y = NULL,
       caption = paste0(
         "Avoid: something no more expensive scores higher by more than the 95% margin of error. Skip: at least a 75% chance of being beaten that way. Toss-up: 50 to 75%.\n",
         "Error margins are modeled (", N_TASKS, " tasks x ", N_RUNS, " runs assumed). Gaps are settings Cursor did not list. Data: Cursor, December 2026.")) +
  base_theme +
  theme(panel.grid = element_blank(), axis.text = element_text(face = "bold", color = "grey15", size = 12))
```

![](figures/fig1-verdict-grid-1.png)<!-- -->

### Figure 2. Error bars for every setting

``` r
ggplot(d, aes(cost_usd, score_pct)) +
  geom_step(data = line, color = "grey55", linewidth = 0.7) +
  geom_line(aes(group = model), color = "grey70", linewidth = 0.5) +
  geom_errorbar(aes(ymin = score_pct - compare_bar, ymax = score_pct + compare_bar, color = verdict),
                width = 0.12, linewidth = 0.7, alpha = 0.75, show.legend = FALSE) +
  geom_point(aes(color = verdict, shape = verdict), size = 3, stroke = 1.3) +
  geom_text_repel(data = subset(d, verdict %in% c("Worth using", "Toss-up")),
                  aes(label = setting, color = verdict), size = 3.2, show.legend = FALSE,
                  nudge_x = -0.35, hjust = 1, direction = "y", min.segment.length = 0.2,
                  segment.size = 0.3, box.padding = 0.12, seed = 3) +
  geom_text_repel(data = subset(d, verdict %in% c("Skip", "Avoid")),
                  aes(label = setting, color = verdict), size = 3.2, show.legend = FALSE,
                  nudge_x = 0.33, nudge_y = -2.2, hjust = 0, direction = "y", min.segment.length = 0.2,
                  segment.size = 0.3, box.padding = 0.12, seed = 3) +
  facet_wrap(~ model, ncol = 4) +
  scale_x_log10(breaks = c(0.03, 0.3, 3, 30), labels = dollars, limits = c(0.0045, 300)) +
  scale_y_continuous(labels = function(x) paste0(x, "%"), limits = c(27, 72)) +
  scale_color_manual(values = VERDICT_COLORS, drop = FALSE) +
  scale_shape_manual(values = VERDICT_SHAPES, drop = FALSE) +
  labs(title = "Error bars for every published setting",
       subtitle = "The gray staircase is the same in every panel: the best score available at each budget from any of the seven models.\nSettings well below the staircase are poor value. Labels sit left of settings worth considering and right of settings to skip or avoid.",
       x = "Average cost per task (log scale)", y = "CursorBench 4.1 score", color = NULL, shape = NULL,
       caption = paste0(
         "Bars are sized for comparison: if bars for two different models do not overlap vertically, the gap exceeds its 95% margin of error.\n",
         "Error bars are modeled (", N_TASKS, " tasks x ", N_RUNS, " runs assumed). Data: Cursor, December 2026.")) +
  base_theme +
  theme(legend.position = "top", legend.justification = "left",
        strip.text = element_text(face = "bold", size = 12.5, hjust = 0),
        panel.spacing = unit(1.1, "lines"), panel.border = element_rect(fill = NA, color = "grey85"))
```

![](figures/fig2-all-error-bars-1.png)<!-- -->

### Figure 3. Performance versus cost, all models together

``` r
best_setting <- ave(d$score_pct, d$model, FUN = max) == d$score_pct
key <- d[best_setting | d$label %in% c("Opus 5.6 High", "Astra Extra High"), ]
key$text <- sprintf("%s%s $%.2f", ifelse(best_setting[as.integer(rownames(key))],
                    paste0(key$model, "\n"), ""), key$setting, key$cost_usd)

# Label positions: dx in powers of ten, dy in points. Unlisted settings use a default.
place <- data.frame(
  label = c("Ember 1.1 Max", "Sol Max", "Opus 5.6 High", "Astra Extra High", "Astra Max",
            "Neon Extra High", "Opus 5.6 Max", "Fable 5.2 Max", "Grok 4.7 Extra High"),
  dx = c(0, -0.04, -0.04, -0.04, 0.04, -0.09, 0.05, 0, 0.05),
  dy = c(5.2, 2.6, 2.0, 2.0, 3.2, -5.8, 0.6, -5.0, 0),
  hj = c(0.5, 1, 1, 1, 0, 0.5, 0, 0.5, 0))
key <- merge(key, place, by = "label", all.x = TRUE)
key$dx[is.na(key$dx)] <- 0.05; key$dy[is.na(key$dy)] <- -1.5; key$hj[is.na(key$hj)] <- 0

ggplot(d, aes(cost_usd, score_pct, color = model)) +
  geom_step(data = line, aes(cost_usd, score_pct), inherit.aes = FALSE, color = "grey15", linewidth = 0.8) +
  geom_line(aes(group = model), alpha = 0.45, linewidth = 0.8) +
  geom_errorbar(data = key, aes(ymin = score_pct - compare_bar, ymax = score_pct + compare_bar),
                width = 0.04, linewidth = 0.8, alpha = 0.6) +
  geom_point(data = d[!d$on_line, ], shape = 21, fill = "white", size = 2.6, stroke = 1.1) +
  geom_point(data = d[d$on_line, ], size = 3.8) +
  geom_text(data = key, aes(x = cost_usd * 10^dx, y = score_pct + dy, label = text, hjust = hj),
            fontface = "bold", size = 3.8, lineheight = 0.95) +
  scale_x_log10(breaks = c(0.03, 0.1, 0.3, 1, 3, 10, 30), labels = dollars, limits = c(0.0155, 100)) +
  scale_y_continuous(labels = function(x) paste0(x, "%"), breaks = seq(30, 70, 5), limits = c(29, 74)) +
  scale_color_manual(values = MODEL_COLORS, guide = "none") +
  labs(title = "Performance versus cost on CursorBench 4.1",
       subtitle = "The black line is the best score available at each budget. Filled dots sit on it; hollow dots are beaten by something that costs the same or less.\nEach colored line is one model, running from its lowest setting (left) to its highest (right).",
       x = "Average cost per task (log scale)", y = "CursorBench 4.1 score",
       caption = paste0(
         "Error bars are shown for selected settings only; Figure 2 has all of them. If two bars do not overlap vertically, the gap exceeds its 95% margin of error.\n",
         "Error bars are modeled (", N_TASKS, " tasks x ", N_RUNS, " runs assumed). Data: Cursor, December 2026.")) +
  base_theme
```

![](figures/fig3-cost-vs-score-1.png)<!-- -->

## 10. Rough proxy for a model Cursor has not scored

Amazon Ergo has no CursorBench score. This predicts one from
FrontierCode-AA 2.0, a separate private coding benchmark. The range
comes from predicting each model with that model left out.

``` r
fc  <- subset(all_scores, !is.na(frontiercode_aa_pct))
fit <- lm(score_pct ~ frontiercode_aa_pct, data = fc)
errors <- unlist(lapply(unique(fc$model), function(m) {
  held_out <- fc$model == m
  part <- lm(score_pct ~ frontiercode_aa_pct, data = fc[!held_out, ])
  fc$score_pct[held_out] - predict(part, fc[held_out, ])
}))
ergo <- unname(predict(fit, data.frame(frontiercode_aa_pct = 28.75)))
round(c(estimate = ergo, low = ergo - 1.96 * sqrt(mean(errors^2)),
        high = ergo + 1.96 * sqrt(mean(errors^2))), 1)
```

    ## estimate      low     high 
    ##     44.6     32.4     56.9
