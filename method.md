---
layout: default
title: Method
description: Paired outcome probabilities, the cost of model selection, partial pooling, and out-of-sample evaluation.
math: true
---

# Method

There are two rather different questions one might ask of a benchmark. The first is which model performed better on the tasks it was given. The second is which model one ought to use on the next set of tasks.

The answer to the first question is available by counting. Almost everything on this page concerns the second.

## What information is required?

Each observation consists of a task attempted by both models under comparable conditions. I use A for the incumbent and B for the alternative.

For the demonstration, I distinguish three outcomes:

- **Pass.** The task was completed as intended.
- **Missed result.** The work was incomplete or incorrect.
- **Unnecessary message.** The agent communicated when it should have remained silent.

These are mutually exclusive primary outcomes in the example. If an existing grader records several failures per task, the definitions would have to be amended accordingly. A prohibited action may warrant excluding a model altogether rather than assigning the action a monetary value.

Each observation also has a category that is known before execution.

For example, I can identify a scheduled customer database sync before it runs. I generally cannot identify a sync that will find nothing new until somebody has performed it. The former is a possible basis for choosing a model. The latter is an observation about its work.

The analysis assumes that the paired tasks are representative of future work within their respective categories. A benchmark assembled specifically to expose failures would require different weights before its results could be used to estimate operating costs.

## A worked example

In the initial demonstration, the 14 account briefs produce the following results.

| A / B | Pass | Missed result | Message |
|---|---:|---:|---:|
| Pass | 8 | 5 | 0 |
| Missed result | 0 | 1 | 0 |
| Message | 0 | 0 | 0 |

B costs 60 cents less per brief and produces five additional missed results.

Using the observed frequencies alone, the break-even cost of a missed result is

$$
\frac{0.60}{5/14} = 1.68.
$$

The model used below adds one observation's worth of symmetric prior information to the entire table. The estimated difference is therefore 5/15 rather than 5/14, giving a break-even cost of $1.80.

This is an estimate of the point at which the expected costs coincide. It does not establish that the two choices are equally good.

## Estimating the paired outcome probabilities

Let $$N_{kij}$$ be the number of tasks in category $$k$$ on which A produces outcome $$i$$ and B produces outcome $$j$$.

Write $$P_k$$ for the corresponding matrix of population probabilities. Conditional on the number of observations, I model the counts as multinomial:

$$
N_k \mid P_k \sim \operatorname{Multinomial}(n_k,P_k).
$$

With $$J$$ possible outcomes, the independent model for each category uses the prior

$$
P_k \sim \operatorname{Dirichlet}
\left(\frac{\alpha}{J^2},\ldots,\frac{\alpha}{J^2}\right).
$$

The demonstration sets $$\alpha=1$$. There are nine cells in the example and four in the binary SWE-bench comparison.

The posterior is

$$
P_k \mid N_k \sim \operatorname{Dirichlet}
\left(N_{kij}+\frac{\alpha}{J^2}\right)_{ij}.
$$

For an outcome $$j$$, define the excess probability under B as

$$
D_{kj}=\sum_i P_{kij}-\sum_i P_{kji}.
$$

The posterior mean is particularly simple:

$$
E[D_{kj}\mid N_k]
=
\frac{N_{k\cdot j}-N_{kj\cdot}}{n_k+\alpha}.
$$

Working with the joint distribution preserves the dependence between the two attempts. Two models that routinely fail on the same tasks provide rather different evidence about their relative performance from two models with identical marginal scores that fail on different tasks.

Agreements matter. For instance, five disagreements out of 15 tasks and five disagreements out of 1,500 tasks do not imply the same difference in failure rates.

### The prior

I chose a symmetric prior because I did not want the analysis to favor either model before observing the benchmark. Symmetry, however, does not make a prior uninformative.

With so few observations, its concentration matters. In the account brief example, changing the total prior concentration from 1 to 4.5 changes the break-even estimate from $1.80 to $2.22.

I would want to know whether a proposed change of default survived reasonable alternative assumptions before recommending it.

## What is the decision worth?

Let $$S_k$$ be the execution cost of A less that of B. Let $$m$$ be the cost of a missed result and $$u$$ the cost of an unnecessary message.

The expected saving per task from changing to B, conditional on the unknown outcome probabilities, is

$$
V_k=S_k-mD_{kM}-uD_{kU}.
$$

A positive value favors B.

Changing either failure cost does not require reestimating the outcome probabilities. The evidence about what the models did remains the same.

The demonstration reports the posterior mean of $$V_k$$, its central 80% credible interval and the probability

$$
p_k=\Pr(V_k>0\mid N_k).
$$

The intervals describe uncertainty about the expected saving per task. They are not prediction intervals for the cost of the next 100 tasks.

The demonstration treats execution costs as fixed assumptions. For the public comparison, I estimate them from the training observations and score the selected models using their recorded expenses. The resulting probabilities are conditional on those cost estimates.

### Break-even costs

Provided the estimated excess probability of a miss is nonzero, the break-even price is

$$
m_k^*=
\frac{S_k-uE[D_{kU}\mid N_k]}
{E[D_{kM}\mid N_k]}.
$$

The direction of the inequality depends on the sign of the denominator.

I suspect it is considerably easier to ask the person responsible for a report whether correcting it is likely to cost more than $1.80 than to ask for a precise monetary valuation of an incomplete report.

### Choosing a default

If the sole objective is to minimize expected cost, choose B whenever the posterior mean of $$V_k$$ is positive.

I also report a more conservative policy:

- **Switch to B:** the estimated saving is positive and its posterior probability of being positive is at least 90%.
- **Keep A:** the estimated saving is negative and its posterior probability of being negative is at least 90%.
- **Review:** neither condition is satisfied. The incumbent remains in place.

The 90% requirement is a policy choice. It does not follow from the statistical model, and it need not minimize expected cost.

## What would better information be worth?

Suppose two decisions each have an even chance of being wrong. On the first decision one stands to lose a dollar. On the second one stands to lose a thousand dollars.

I would not allocate the same amount of effort to investigating both.

The expected opportunity losses from choosing A and B are respectively

$$
R_A=E[\max(V_k,0)\mid N_k],
$$

$$
R_B=E[\max(-V_k,0)\mid N_k].
$$

For a decision maker minimizing expected cost, the expected value of perfect information per task is

$$
\operatorname{EVPI}_k=\min(R_A,R_B).
$$

If a routine will run another $$H_k$$ times before the next model review, then $$H_k\operatorname{EVPI}_k$$ is an upper bound on what it would be worth spending to resolve this uncertainty, assuming the underlying probabilities and prices remain fixed.

An additional benchmark would ordinarily be worth less than perfect information.

This is why the demonstration does not claim that a particular number of additional tasks will settle a close decision.

## Should we combine evidence across categories?

I would be reluctant to assume that the overall failure rate of a model on an invoice reconciliation tells us very much about its failure rate on a research assignment.

A somewhat weaker assumption is that, when the models disagree in a particular way, the direction of that disagreement may be similar across categories.

Consider an unordered pair of outcomes $$i,j$$. Within a category let

$$
q_k=\frac{P_{kij}}{P_{kij}+P_{kji}}.
$$

This is the conditional probability that the disagreement takes one direction rather than the other.

Under the independent Dirichlet model,

$$
q_k\sim\operatorname{Beta}(a,a),
\qquad a=\frac{\alpha}{J^2}.
$$

I compare two possibilities for each outcome pair:

1. Each category has its own directional probability.
2. All categories share one directional probability.

The prior odds are equal. Write $$x_k=N_{kij}$$ and $$y_k=N_{kji}$$. The Bayes factor in favor of sharing is

$$
\mathrm{BF}=
\frac{
B(a+\sum_k x_k,a+\sum_k y_k)/B(a,a)
}{
\prod_k B(a+x_k,a+y_k)/B(a,a)
}.
$$

I average the two posterior directional means using their posterior model probabilities. The frequency of each type of disagreement is still estimated separately within each category.

This is an experimental alternative to the independent estimator. It is not used to calculate the interactive demonstration's intervals or probabilities.

![Estimated net savings by routine under independent estimation and directional pooling.]({{ '/assets/regimes_pooling.png' | relative_url }})

The intervals in the figure belong to the independent model. The alternative estimates illustrate the effect of sharing directional information.

### Simulation study

There is no particular reason to adopt a more complicated estimator merely because it is available.

I compare the alternatives in two simulated settings. In the first, the outcome distributions differ substantially across routines. In the second, they are identical, although execution costs still differ.

The quantity of interest is regret: the additional cost of the chosen rule relative to the rule that knows the true outcome probabilities.

{% if site.data.pooling %}

{% include table.html report=site.data.pooling.regret %}

{{ site.data.pooling.note }}

{% include table.html report=site.data.pooling.diagnostics %}

{% endif %}

The denominators in the final table matter. An estimator can produce very few incorrect recommendations by declining to make recommendations.

These simulations are checks under specified data-generating processes. They are not a guarantee of calibration on an unfamiliar benchmark.

## The public benchmark comparison

I use the February 17, 2026 submissions of Gemini 3 Flash and MiniMax M2.5, both evaluated with mini-SWE-agent 2.0.0.

The [published records](https://github.com/SWE-bench/swe-bench.github.io/blob/master/data/leaderboards.json) contain the individual issue identifiers, whether each issue was resolved, and the reported cost of each attempt.

I chose this pair because the aggregate scores were identical and the costs were substantially different. The comparison is exploratory.

### How much improvement should we expect by chance?

Suppose repository $$k$$ contains $$d_k$$ issues on which exactly one model succeeded. Let $$X_k$$ be the number resolved by Gemini alone.

If I choose the model with the higher score in each repository and evaluate that choice on the same observations, the improvement over always using MiniMax is

$$
G=\sum_k \max(2X_k-d_k,0).
$$

Let $$D=\sum_k d_k$$ and let $$W$$ be the total number of Gemini-only successes.

Under the assumption that the direction of a disagreement is exchangeable across issues, conditional on the observed margins,

$$
\Pr(X_1=x_1,\ldots,X_K=x_K)
=
\frac{\prod_k \binom{d_k}{x_k}}{\binom{D}{W}},
\qquad \sum_k x_k=W.
$$

The implementation calculates the distribution of $$G$$ exactly by dynamic programming.

This is a test of a particular assumption about the disagreements. It does not establish that model selection is useless, or that no other characteristic of an issue would be predictive.

### Evaluating the rules

For each issue I exclude its outcomes and costs, estimate the rule on the remaining issues and evaluate the selected model on the excluded issue.

The alternatives are:

- One model selected for all repositories using estimated cost.
- The model with more resolutions in the repository.
- A model selected by posterior expected cost within each repository.
- The corresponding directional pooling estimator.
- The conservative 90% policy.

The cost-sensitive rules treat Gemini as the incumbent. If an issue has no remaining training observations from its repository, these rules retain Gemini. The simple resolution-count rule breaks ties in favor of MiniMax.

{% if site.data.swebench %}

{% include table.html report=site.data.swebench.priced %}

{% endif %}

The monetary values assigned to an unresolved issue are hypothetical. Positive entries represent savings relative to always using MiniMax, including the assumed cost of unresolved issues.

Because the two individual models resolved equally many issues, a random mixture independent of the issue would also resolve 379 issues in expectation, regardless of the mixing probability. When a rule's expenditure lies between the two individual expenditures, this also provides a same-budget comparison.

Leave-one-out evaluation avoids using an issue to select its own model. It does not make the resulting 500 predictions independent. In particular, removing a single observation can reverse a closely contested repository score.

I would want to repeat this exercise across other model pairs and on genuinely subsequent tasks before drawing conclusions about the usefulness of any particular rule.

## Further illustrations

The following animations are generated from the simulator.

- [Variation between independent benchmark samples]({{ '/assets/rerun_noise.gif' | relative_url }})
- [The effect of sharing information]({{ '/assets/regimes_pooling.gif' | relative_url }})
- [Changing the cost of a missed result]({{ '/assets/pricing.gif' | relative_url }})
- [Adding observations to an existing benchmark]({{ '/assets/evidence.gif' | relative_url }})

The [repository]({{ site.repo }}) contains the implementation and reproduction instructions.
