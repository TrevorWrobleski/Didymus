---
layout: default
title: Didymus
description: When is it worth paying for a more expensive language model? An investigation using paired benchmark results.
demo: true
---

# Didymus

In July, Viktor reported that GPT-5.6 Sol and Claude Fable 5 both scored 76% on its adjusted benchmark. It cost $33.55 to run Sol and $96.35 to run Fable. My first question on reading the [results](https://viktor.com/research/gpt-5-6-vs-claude-agent-benchmark) was what, if anything, Viktor got for the additional $62.80.

The authors give a reasonably good answer. Asked to collect information from three months of company history, the GPT models stopped looking too soon. The Claude models completed the task. On another occasion, a scheduled sync found nothing new to report, and the Claude models informed the user of this fact when the instructions were to say nothing.

It is easy enough, having seen the results, to say which model one would have preferred in either case. I am considerably more interested in whether one could have made that distinction beforehand.

Viktor already allows a team to choose a model for an individual [scheduled routine](https://viktor.com/docs/scheduled-tasks) or [channel](https://viktor.com/docs/settings-overview). I would like to build a tool to help determine when it is worth doing so. This is my proposal for the [Builder Fellowship](https://viktor.com/fellowship) in February 2027.

## How much does the cheaper model save?

Suppose it costs 90 cents to prepare a weekly account brief using one model and 30 cents using another. Switching saves $31.20 a year. If the person responsible for the brief costs the company $60 an hour, one additional half hour spent correcting it would account for nearly the entire saving.

For a single weekly report, I doubt I would spend much time investigating the matter. For a company running several thousand routines on behalf of its customers, it seems a question worth answering.

The following example is constructed. A is the current model and B costs a third as much. Both complete 38 of the first 50 tasks successfully, although they do not complete the same 38.

{% include demo.html %}

In the original example, B misses five account brief results that A gets right. Allowing for the small number of observations, the estimated saving disappears if an additional missed result costs more than $1.80.

Try changing that assumption. Then draw another sample without changing the costs. The distinction is worth making. In the first case, we disagree about the value of the work. In the second, we are uncertain about the performance of the models.

All prices and frequencies in this example are illustrative. They are neither Viktor's charges nor estimates of its operating costs.

## Does knowing the task actually help?

Viktor has published the results of its comparison, but I do not have its individual task records. There is, however, a similar comparison one can make using public data.

On [SWE-bench Verified](https://www.swebench.com/), Gemini 3 Flash and MiniMax M2.5 each resolved 379 of 500 software issues using the same version of mini-SWE-agent. The reported costs were approximately $178 and $37, respectively.

Before attempting an issue, we know which repository it comes from. Suppose we simply use whichever model has resolved more issues in that repository, choosing MiniMax in the event of a tie.

{% if site.data.swebench %}

{% include table.html report=site.data.swebench.main %}

{{ site.data.swebench.interpretation }}

There is a further difficulty with the first estimate. Even if the repository told us nothing about which model would win a disagreement, we could still improve on the aggregate score by looking through the results and choosing the better model for each repository.

Keeping the overall scores and the location of every disagreement fixed, I calculated how much improvement we would expect from doing precisely this under that assumption.

{{ site.data.swebench.null_result }}

{% endif %}

The [method page]({{ '/method.html' | relative_url }}) gives the calculation, the results of applying cost-sensitive rules to the same data, and a simulation study of when it helps to combine evidence across tasks.

Individual results are not always published. Cursor, for example, gives average scores and costs for its own benchmark, but no error bars and no task records. In a [separate note]({{ '/cursorbench.html' | relative_url }}), I estimate how far those scores could move by chance and ask which of 33 model settings are worth paying for.

## What I would build in Warsaw

I would like an engineer to be able to give Didymus the results of a model comparison and obtain a report showing which defaults, if any, ought to change, what those changes are likely to save, and which previously successful tasks would have failed under the proposed rule.

I would also like the report to make a comparison that is easily overlooked: how much better is this arrangement than simply using the cheaper model everywhere?

If the answer is very little, I would consider that a useful result.

[Four-week plan]({{ '/plan.html' | relative_url }}) · [Source code]({{ site.repo }})
