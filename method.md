---
title: Method
math: true
description: The statistics behind Didymus, what the demo computes, and what the full version would add.
---

# Method

This page describes what the demo computes and what the full version would change. A is the current default model, B is the candidate, and k indexes kinds of work.

## Data

Both models attempt each task once. Each attempt ends in one of three outcomes: a pass, a missed result (the work was incomplete or wrong), or a needless message (the model acted or spoke when it should have stayed quiet). Each task is tagged with its kind of work using only what is known before the task starts, such as the request, the channel, or whether the task is scheduled.

That last condition is what makes a regime usable. The model has to be chosen when the request arrives, so a grouping that depends on how the task turned out cannot drive the choice.

## Paired differences

Failures are weighted: a missed result counts 1 and a needless message counts w, which the team sets. For task i, let x_i be A's weighted failure minus B's, so positive values favor B. For kind k with n_k tasks:

$$\hat\delta_k = \frac{1}{n_k + 1} \sum_{i \in k} x_i, \qquad s_k^2 = \frac{1}{n_k + 1}\left( \frac{1 + \sum_{i \in k} x_i^2}{n_k + 1} - \hat\delta_k^2 \right)$$

The estimate δ̂_k is the weighted failures avoided per task by moving kind k to B. The +1 terms add half a task that only A fails and half a task that only B fails. That keeps the variance positive in a small group with no disagreements, and shrinks the estimate slightly toward no difference.

Pairing is what makes small benchmarks usable. A task that both models pass contributes nothing, and neither does a task they both fail in the same way. The shared difficulty of a task drops out, and only disagreements carry information.

## Partial pooling and regimes

The per-kind estimates are modeled as

$$\hat\delta_k \mid \delta_k \sim N(\delta_k,\ s_k^2), \qquad \delta_k \sim N(\mu,\ \tau^2)$$

with a flat prior on μ and a uniform prior on τ over [0, 2]. The parameter τ is the spread of the true gap across kinds of work. If τ is near zero, one model is better or worse by about the same amount everywhere, and one default is enough. If τ is large, the better model depends on the kind of work.

Given τ, the posterior for each kind is normal:

$$B_k = \frac{s_k^2}{s_k^2 + \tau^2}, \qquad m_k = (1 - B_k)\,\hat\delta_k + B_k\,\hat\mu_\tau, \qquad v_k = (1 - B_k)\, s_k^2 + B_k^2\, \mathrm{Var}(\hat\mu_\tau)$$

where μ̂_τ is the precision-weighted mean of the estimates. Kinds with few tasks have a large s_k², so a large B_k, and are pulled furthest toward the overall gap.

The demo averages these posteriors over a grid of 241 values of τ, weighted by the posterior of τ. The usual shortcut is to plug in a single estimate of τ, and it fails here. With four kinds of work the estimate is often exactly zero, which pools everything and overstates certainty. In the demo's scenario at 42 tasks, the plug-in version told research to switch in 21% of runs, although switching research is worse. Averaging over τ brought that down to 8%.

Each run also reports Cochran's Q and I²:

$$Q = \sum_k \frac{(\hat\delta_k - \bar\delta)^2}{s_k^2}, \qquad I^2 = \max\left(0,\ \frac{Q - (K-1)}{Q}\right)$$

where δ̄ is the precision-weighted mean and K the number of kinds. I² is the share of the spread between kinds that noise does not explain, and Q is compared with a chi-squared distribution on K − 1 degrees of freedom.

### Pooling is a trade-off

Pooling pulls extreme kinds toward the middle. That helps when the kinds of work behave alike, because it stops a small group from producing an overconfident call. It costs accuracy when one kind of work differs sharply from the rest. The script `scripts/pooling_check.py` measures both cases. Regret is the extra net cost, per 100 new tasks, of the rule chosen compared with the best rule given the true numbers.

| World | Method | Regret per 100 tasks | Wrong when decisive |
|---|---|---|---|
| Better model depends on the work | pooled | 6,829 credits | 7.9% |
| Better model depends on the work | each kind alone | 4,187 credits | 5.7% |
| B slightly worse everywhere | pooled | 3,833 credits | 3.4% |
| B slightly worse everywhere | each kind alone | 5,355 credits | 10.3% |

With four kinds of work, the data cannot fully tell these two worlds apart. Deciding how much to pool, and checking that decision, is part of the February work.

## Pricing the decision

Let λ be the credits one missed result costs, so a needless message costs wλ, and let S_k be the credits B saves per task of kind k. The net value of switching kind k, per task, is

$$V_k = \lambda\,\delta_k + S_k, \qquad P(V_k > 0) = \sum_g \pi(\tau_g)\ \Phi\left(\frac{\lambda\, m_k(\tau_g) + S_k}{\lambda \sqrt{v_k(\tau_g)}}\right)$$

The verdict is "switch" when this probability is at least 0.9, "keep" when it is at most 0.1, and "too close to call" otherwise. The thresholds express how much risk the team accepts, and changing them takes one line. The report also gives the expected net credits per 100 tasks with an 80% interval, which is usually the number a product decision needs.

## Checking a rule

A rule assigns each kind of work to A or B. On new tasks it is compared with three alternatives: always A, always B, and a random mix that sends each task to B with probability q, where q is set so that the mix spends the same credits as the rule. Spending less than the expensive model is easy. Beating the same-budget mix shows that the rule puts each model where it does better. The report also counts the failed tasks the rule fixes and the passing tasks it breaks, compared with the current default.

In the demo the true outcome probabilities are known, so these comparisons are exact expectations. On real data they would use held-out tasks, with cross-fitting so that no task both shapes a rule and scores it.

## Planning the next tests

For a close call, the demo asks how many more tasks a would push the probability past 0.9 or below 0.1 if the current estimate held:

$$a_k = \sigma_k^2 \left( \frac{1}{T_k} - \frac{1}{v_k} \right), \qquad T_k = \left( \frac{|m_k + S_k/\lambda|}{z_{0.9}} \right)^2$$

Here σ_k² is the per-task variance of x, and m_k and v_k are the posterior mean and variance. When m_k + S_k/λ is close to zero, a_k becomes large. The report then says the kind of work is near break-even instead of asking for hundreds of tasks, because either choice costs about the same.

The projection is a rough guide. Checking the verdict after every new batch also raises the chance of a false call, the same problem as peeking at an A/B test. The full version would plan tests by the expected value of sample information, which splits a testing budget across kinds of work by how much each batch is expected to reduce the cost of a wrong decision, and it would account for repeated looks.

## What the full version adds

- A hierarchical logistic model of the outcome probabilities, with model-by-kind effects, fitted with full Bayesian inference.
- Repeated runs of the same task, to separate run-to-run randomness from real differences between models.
- Uncertainty in the grader. An LLM judge makes errors too, and its errors can favor one model's style.
- Comparisons among more than two models.
- A calibration study: simulations with known answers, checking that a 90% verdict is right about 90% of the time across realistic scenarios.

## Reproducing the numbers

```
pip install -r requirements.txt
python examples/report.py        # verdict table for one simulated run
python scripts/make_gifs.py      # redraws the animations
python scripts/pooling_check.py  # the figures in this section
```
