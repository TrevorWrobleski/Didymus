"""A simulated benchmark. All numbers are invented for illustration.

Model A is the current default and costs about three times as much as model B.
Over all 42 tasks the two pass about equally often, but not on every kind of work.
Outcome probabilities are (pass, missed result, needless message).
"""

import numpy as np

SCENARIO = [
    {
        "kind": "Research across months of history",
        "n": 12,
        "credits_a": 900, "credits_b": 320,
        "probs_a": (0.90, 0.06, 0.04),
        "probs_b": (0.60, 0.38, 0.02),
    },
    {
        "kind": "Scheduled syncs",
        "n": 14,
        "credits_a": 150, "credits_b": 50,
        "probs_a": (0.60, 0.04, 0.36),
        "probs_b": (0.92, 0.06, 0.02),
    },
    {
        "kind": "Status questions",
        "n": 10,
        "credits_a": 250, "credits_b": 90,
        "probs_a": (0.82, 0.04, 0.14),
        "probs_b": (0.80, 0.16, 0.04),
    },
    {
        "kind": "Stale-instruction cleanup",
        "n": 6,
        "credits_a": 400, "credits_b": 140,
        "probs_a": (0.78, 0.18, 0.04),
        "probs_b": (0.60, 0.36, 0.04),
    },
]

# Share of tasks where both models face the same difficulty draw. Real benchmarks have
# this structure: some tasks are hard for every model, which is why pairing helps.
SHARED_DIFFICULTY = 0.5


def _outcome(u, probs):
    if u < probs[0]:
        return 0
    if u < probs[0] + probs[1]:
        return 1
    return 2


def simulate(rng, scenario=SCENARIO, scale=1, shared=SHARED_DIFFICULTY):
    """One benchmark run: every task is attempted once by each model."""
    run = []
    for s in scenario:
        n = s["n"] * scale
        a, b = np.empty(n, dtype=int), np.empty(n, dtype=int)
        for i in range(n):
            if rng.random() < shared:
                u_a = u_b = rng.random()
            else:
                u_a, u_b = rng.random(), rng.random()
            a[i] = _outcome(u_a, s["probs_a"])
            b[i] = _outcome(u_b, s["probs_b"])
        run.append({**s, "n": n, "a": a, "b": b})
    return run


def prefix(run, scale):
    """The first n * scale tasks of each kind. Taking prefixes of one long run is the
    same as adding new tasks to a benchmark while keeping the ones already observed."""
    out = []
    for r, s in zip(run, SCENARIO):
        n = s["n"] * scale
        out.append({**r, "n": n, "a": r["a"][:n], "b": r["b"][:n]})
    return out
