"""Compare model-selection policies under known data-generating processes."""

import numpy as np

from didymus.core import (
    DEFAULT_MISS,
    DEFAULT_MESSAGE,
    fit,
    price,
    posterior_mean,
    expected_value,
    directional_mean,
)

from didymus.scenario import (
    WORLD,
    COMMON,
    GAPS,
    VOLUMES,
    ROUTINES,
    simulate,
)

from scripts import SITE_DATA, dump, money, table


POLICIES = (
    "Always A",
    "Always B",
    "One estimated default",
    "Independent means",
    "Directional pooling",
    "90% rule",
)


def study(world, reps=1_000, seed=747, posterior_draws=2_048):
    """Regret per 100 new tasks at the assumed production mix.

    Each simulated benchmark is evaluated against the true population
    outcome probabilities, not against the data used to fit its rule.
    """
    if reps < 2:
        raise ValueError("At least two repetitions are required.")

    rng = np.random.default_rng(seed)

    weights = VOLUMES / VOLUMES.sum()

    true_net = expected_value(
        world, GAPS, DEFAULT_MISS, DEFAULT_MESSAGE
    )

    oracle = np.maximum(true_net, 0)

    regrets = np.empty((reps, len(POLICIES)))

    decisive = 0
    wrong = 0
    covered = 0
    calls = 0

    for i in range(reps):
        counts = simulate(rng, world)

        independent = expected_value(
            posterior_mean(counts),
            GAPS,
            DEFAULT_MISS,
            DEFAULT_MESSAGE,
        )

        pooled = expected_value(
            directional_mean(counts),
            GAPS,
            DEFAULT_MISS,
            DEFAULT_MESSAGE,
        )

        one_default = bool(weights @ independent > 0)

        guarded = []

        for k, (t, gap) in enumerate(zip(counts, GAPS)):
            model = fit(
                t,
                gap,
                draws=posterior_draws,
                seed=380 + i * len(ROUTINES) + k,
            )

            result = price(
                model,
                DEFAULT_MISS,
                DEFAULT_MESSAGE,
            )

            switch = result.action == "Switch to B"
            keep = result.action == "Keep A"

            guarded.append(switch)

            calls += 1

            covered += int(
                result.low <= true_net[k] <= result.high
            )

            if switch or keep:
                decisive += 1

                wrong += int(
                    (switch and true_net[k] < 0)
                    or (keep and true_net[k] > 0)
                )

        choices = np.array([
            np.zeros(len(ROUTINES)),
            np.ones(len(ROUTINES)),
            np.full(len(ROUTINES), one_default),
            independent > 0,
            pooled > 0,
            guarded,
        ], dtype=float)

        # Loss relative to choosing the better model in each category
        # with perfect knowledge of the true expected costs.
        regrets[i] = 100 * (
            (oracle[None, :] - choices * true_net[None, :])
            @ weights
        )

    difference = regrets[:, 4] - regrets[:, 3]

    return {
        "regret": regrets.mean(axis=0),
        "paired_difference": float(difference.mean()),
        "paired_se": float(
            difference.std(ddof=1) / np.sqrt(reps)
        ),
        "decisive": decisive / calls,
        "wrong": wrong / decisive if decisive else None,
        "coverage": covered / calls,
    }


def build(reps=1_000):
    settings = (
        ("Different outcomes", WORLD, 747),
        ("Common outcomes", COMMON, 380),
    )

    outcomes = [
        (label, study(world, reps=reps, seed=seed))
        for label, world, seed in settings
    ]

    regret_rows = []

    for i, policy in enumerate(POLICIES):
        regret_rows.append([
            policy,
            *[
                money(result["regret"][i])
                for _, result in outcomes
            ],
        ])

    diagnostic_rows = []

    for label, result in outcomes:
        wrong = result["wrong"]

        diagnostic_rows.append([
            label,
            f'{result["decisive"]:.1%}',
            "Not applicable" if wrong is None else f"{wrong:.1%}",
            f'{result["coverage"]:.1%}',
        ])

    regret = table(
        "Expected regret per 100 future tasks. Lower is better.",
        ["Policy", "Different outcomes", "Common outcomes"],
        regret_rows,
    )

    diagnostics = table(
        "Diagnostics for the independent model and its 90% policy.",
        [
            "Setting",
            "Decisive",
            "Wrong when decisive",
            "80% interval coverage",
        ],
        diagnostic_rows,
    )

    differences = []

    for label, result in outcomes:
        differences.append(
            f'{label.lower()}: '
            f'{money(result["paired_difference"], True)} '
            f'(Monte Carlo SE {money(result["paired_se"])})'
        )

    note = (
        f"Each setting uses {reps:,} independent benchmarks of "
        f"50 paired tasks. A missed result costs $6 and an unnecessary "
        f"message costs $0.25. The change in regret from using "
        f"directional pooling rather than independent means is "
        + "; ".join(differences)
        + ". Negative differences favor pooling. The simulation uses "
        "2,048 posterior draws per fitted category."
    )

    dump(
        SITE_DATA / "pooling.json",
        {
            "regret": regret,
            "diagnostics": diagnostics,
            "note": note,
        },
    )

    print()
    print("Simulation results")

    for row in regret_rows:
        print(" | ".join(row))

    print()
    print(note)

    for row in diagnostic_rows:
        print(" | ".join(row))


if __name__ == "__main__":
    build()
