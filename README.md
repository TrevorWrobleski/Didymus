# Didymus

When is it worth paying for a more expensive language model?

Didymus compares the results of two models that attempted the same tasks. It estimates the difference in operating cost after allowing for the consequences of failed work and evaluates whether choosing a model by task category improves on using one model throughout.

[Interactive example](https://trevorwrobleski.github.io/Didymus/) ·
[Method](https://trevorwrobleski.github.io/Didymus/method.html) ·
[CursorBench](https://trevorwrobleski.github.io/Didymus/cursorbench.html) ·
[Four-week plan](https://trevorwrobleski.github.io/Didymus/plan.html)

## Installation

Use Python 3.12 or a compatible newer version.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run the example

```bash
python -m examples.report
```

The initial example consists of 50 paired tasks. Each model passes 38.

The default assumptions are $6 per missed result and $0.25 per unnecessary message.

| Routine | Tasks | Estimated net savings per 100 tasks |
|---|---:|---:|
| Account brief | 14 | -$140.00 |
| CRM sync | 16 | +$17.35 |
| Support digest | 11 | -$75.83 |
| Invoice check | 9 | +$26.00 |

Positive savings favor model B. These are posterior means for the constructed example, not observed business savings.

Change the assumptions:

```bash
python -m examples.report --miss 3 --message 0.50
python -m examples.report --sample 1
python -m examples.report --sample 1 --scale 4
python -m examples.report --prior 4.5
```

## Use an existing benchmark

The prototype accepts a CSV with one row per paired task.

```csv
task_id,routine,a,b,cost_a,cost_b
brief-001,Account brief,pass,miss,0.90,0.30
brief-002,Account brief,pass,pass,0.90,0.30
sync-001,CRM sync,message,pass,0.15,0.05
sync-002,CRM sync,pass,pass,0.15,0.05
```

```bash
python -m examples.report benchmark.csv --miss 6 --message 0.25
```

For a grader with pass/fail outcomes only, encode failures as `miss` and use:

```bash
python -m examples.report benchmark.csv --binary --miss 10
```

Requirements:

- A task identifier must be unique.
- Both models must have attempted the same task.
- Outcomes must be `pass`, `miss` or `message`.
- The routine must be identifiable before execution.
- Costs must be finite, nonnegative and expressed in the same unit.

The prototype conditions on the mean observed execution cost in each category. It does not yet propagate uncertainty in those cost estimates.

Do not commit confidential benchmark files to a public repository.

## Reproduce the empirical comparison

```bash
python -m scripts.swebench
```

The first run downloads the official SWE-bench leaderboard records and extracts the two specified submissions.

The comparison uses:

- `20260217_mini-v2.0.0_gemini-3-flash-high`
- `20260217_mini-v2.0.0_minimax-2-5-high`

The extracted inputs are cached in `data/swebench-pair.json`. The individual model choices are written to `data/choices.csv`.

The analysis reports:

- The results of using either model everywhere.
- Repository-specific model selection with and without the evaluated issue.
- The exact conditional distribution of the apparent in-sample improvement under exchangeable disagreement directions.
- Cost-sensitive leave-one-out comparisons.

A local copy of the original leaderboard can be supplied instead:

```bash
python -m scripts.swebench --source leaderboards.json
```

## Reproduce the simulation study

```bash
python -m scripts.pooling_check
```

The study compares independent estimation with a model that averages shared and independent disagreement directions. It reports expected regret, the proportion of decisive recommendations, errors among decisive recommendations and interval coverage.

All simulation parameters are specified in `didymus/scenario.py`.

## Generate the website

```bash
python -m scripts.build
```

This generates the public comparison, simulation results, interactive examples, figures and animations.

Individual components can be regenerated separately:

```bash
python -m scripts.demo
python -m scripts.make_gifs
python -m scripts.make_gifs --stills-only
```

The website uses GitHub Pages and Jekyll. Commit the generated `_data` files and assets along with the source files.

JavaScript displays precomputed results. The statistical calculations are performed by the same Python implementation used for the command-line report.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Repository

```text
didymus/core.py           Statistical estimation and decisions
didymus/scenario.py       Constructed and simulated benchmarks
examples/report.py        Command-line comparison
scripts/swebench.py       Public benchmark analysis
scripts/pooling_check.py  Simulation study
scripts/demo.py           Interactive example data
scripts/make_gifs.py      Figures and animations
scripts/build.py          Complete site build
assets/demo.js            Interactive controls
tests/                    Numerical and input validation tests
```

## CursorBench note

[Which model settings are worth paying for?](https://trevorwrobleski.github.io/Didymus/cursorbench.html) estimates error bars for CursorBench 4.1, which publishes average scores and costs but not individual results. It compares 33 settings across seven models and finds 11 that are beaten by something costing the same or less.

![Verdict for each of 33 model settings](assets/cursorbench-use-or-avoid.png)

The code and data are in [`cursorbench-kit`](cursorbench-kit).

| File | Contents |
|---|---|
| `cursorbench-analysis.Rmd` | The full analysis |
| `cursorbench41.csv` | Published CursorBench scores and costs |
| `deepswe_runs.csv` | DeepSWE results used to measure luck |
| `terminal_bench_counts.csv` | Terminal-Bench 2 results used to measure luck and check the method |

To reproduce it, open `cursorbench-kit/cursorbench-analysis.Rmd` in RStudio, install the packages listed at the top, and click Knit. The knitted analysis is also published at [CursorBench analysis](https://trevorwrobleski.github.io/Didymus/cursorbench-kit/cursorbench-analysis.html).

## Limitations

The statistical model assumes representative paired observations, mutually exclusive outcome labels and reasonably stable task distributions.

The project does not infer why a model failed, establish the accuracy of the grader or estimate the value of users' stylistic preferences.

The public comparison is exploratory. It should not be interpreted as a recommendation about software engineering models in general.

## Status

Research prototype and proposal for the Viktor Builder Fellowship, February 2027.

No private Viktor data or source code is used.

Third-party benchmark data remain subject to their original terms.
