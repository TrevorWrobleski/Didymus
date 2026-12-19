"""Generate all browser demonstration results in Python."""

import numpy as np

from didymus.core import (
    DEFAULT_MISS,
    DEFAULT_MESSAGE,
    fit,
    price,
    break_even,
)

from didymus.scenario import (
    ROUTINES,
    GAPS,
    VOLUMES,
    benchmark,
    pass_counts,
)

from scripts import ASSETS, SITE_DATA, dump, money, probability


SAMPLES = 8
SCALES = (1, 2, 4, 6)

MISSES = (
    0.0, 0.50, 1.0, 1.50, 1.80,
    2.0, 3.0, 6.0, 10.0, 20.0,
)

MESSAGES = (
    0.0, 0.10, 0.25, 0.50, 1.0, 3.0, 6.0,
)


def key(miss, message):
    return f"{miss:.2f}:{message:.2f}"


def crossing_text(model, message):
    value, direction = break_even(model, message)

    if direction in ("above", "below"):
        return (
            f"B has lower expected cost when a missed result "
            f"costs {direction} {money(value)}, holding the "
            f"message cost fixed."
        )

    if direction == "always_b":
        return (
            "At the estimated outcome rates, B has lower expected "
            "cost at every nonnegative price of a missed result."
        )

    if direction == "always_a":
        return (
            "At the estimated outcome rates, A has lower expected "
            "cost at every nonnegative price of a missed result."
        )

    return "The estimated expected costs are equal."


def observations(routine, t):
    n = int(t.sum())

    passed_a = int(t[0, :].sum())
    passed_b = int(t[:, 0].sum())

    fixed = int(t[1:, 0].sum())
    broken = int(t[0, 1:].sum())

    missed_a = int(t[1, :].sum())
    missed_b = int(t[:, 1].sum())

    message_a = int(t[2, :].sum())
    message_b = int(t[:, 2].sum())

    return {
        "name": routine.name,
        "n": n,
        "observed": (
            f"A passed {passed_a} of {n}; B passed {passed_b}. "
            f"Relative to A, B fixed {fixed} and broke {broken}. "
            f"Missed results (A/B): {missed_a}/{missed_b}. "
            f"Unnecessary messages (A/B): {message_a}/{message_b}. "
            f"Execution costs: {money(routine.cost_a)} and "
            f"{money(routine.cost_b)} per task."
        ),
    }


def annual_summary(results):
    means = np.array([r.mean for r in results])

    guarded = np.array([
        r.action == "Switch to B"
        for r in results
    ])

    gross = float(VOLUMES @ GAPS)

    all_b = float(VOLUMES @ means)

    expected_rule = float(
        VOLUMES @ np.maximum(means, 0)
    )

    guarded_rule = float(
        VOLUMES @ (means * guarded)
    )

    better_default = max(0.0, all_b)
    improvement = guarded_rule - better_default

    annual = (
        f"Using B everywhere saves {money(gross)} in execution "
        f"expenses. After allowing for failures, its estimated "
        f"annual saving relative to A is {money(all_b, True)}."
    )

    comparison = (
        f"Choosing by expected cost: {money(expected_rule, True)} "
        f"per year relative to A. Using the 90% rule: "
        f"{money(guarded_rule, True)}. The latter differs from "
        f"the better single default by {money(improvement, True)}."
    )

    return annual, comparison


def make_case(sample, scale):
    tables = benchmark(sample, scale)

    models = [
        fit(t, gap)
        for t, gap in zip(tables, GAPS)
    ]

    base = [
        observations(r, t)
        for r, t in zip(ROUTINES, tables)
    ]

    a, b = pass_counts(tables)
    total = int(tables.sum())

    if sample == 0 and scale == 1:
        identity = "Constructed example"
    elif sample == 0:
        identity = "Constructed first 50 tasks plus simulated observations"
    else:
        identity = f"Simulated sample {sample} of {SAMPLES}"

    label = f"{identity}. A passed {a} of {total}; B passed {b}."

    prices = {}

    for miss in MISSES:
        for message in MESSAGES:
            results = [
                price(model, miss, message)
                for model in models
            ]

            rows = []

            for model, r in zip(models, results):
                rows.append({
                    "mean": money(100 * r.mean, True),
                    "prob": probability(r.probability),
                    "action": r.action,

                    "interval": (
                        "80% credible interval for expected net "
                        f"savings per 100 tasks: {money(100*r.low)} "
                        f"to {money(100*r.high)}."
                    ),

                    "threshold": crossing_text(model, message),

                    "loss": (
                        "Expected opportunity loss per 100 tasks: "
                        f"{money(100*r.loss_a)} if A is chosen; "
                        f"{money(100*r.loss_b)} if B is chosen. "
                        "The corresponding value of perfect "
                        f"information is {money(100*r.evpi)}."
                    ),
                })

            annual, comparison = annual_summary(results)

            prices[key(miss, message)] = {
                "rows": rows,
                "annual": annual,
                "comparison": comparison,
            }

    return {
        "label": label,
        "base": base,
        "prices": prices,
    }


def build():
    for sample in range(SAMPLES + 1):
        for scale in SCALES:
            data = make_case(sample, scale)

            dump(
                ASSETS / "cases" / f"{sample}-{50*scale}.json",
                data,
            )

            if sample == 0 and scale == 1:
                view = data["prices"][
                    key(DEFAULT_MISS, DEFAULT_MESSAGE)
                ]

                rows = [
                    {**base, **detail}
                    for base, detail in zip(
                        data["base"], view["rows"]
                    )
                ]

                initial = {
                    "samples": SAMPLES,
                    "misses": [f"{x:.2f}" for x in MISSES],
                    "messages": [f"{x:.2f}" for x in MESSAGES],
                    "sizes": [50*s for s in SCALES],
                    "default_miss": f"{DEFAULT_MISS:.2f}",
                    "default_message": f"{DEFAULT_MESSAGE:.2f}",
                    "label": data["label"],
                    "rows": rows,
                    "annual": view["annual"],
                    "comparison": view["comparison"],
                }

                dump(SITE_DATA / "demo.json", initial)

    print("Interactive demonstration generated.")


if __name__ == "__main__":
    build()
