"""Constructed illustration and independently simulated paired tasks."""

from dataclasses import dataclass

import numpy as np

from .core import fit


@dataclass(frozen=True)
class Routine:
    name: str
    cost_a: float
    cost_b: float
    annual: int

    @property
    def gap(self):
        return self.cost_a - self.cost_b


ROUTINES = (
    Routine("Account brief", 0.90, 0.30, 52),
    Routine("CRM sync", 0.15, 0.05, 365),
    Routine("Support digest", 0.30, 0.10, 250),
    Routine("Invoice check", 0.39, 0.13, 12),
)

GAPS = np.array([r.gap for r in ROUTINES])
VOLUMES = np.array([r.annual for r in ROUTINES], dtype=float)

# Rows: A outcome. Columns: B outcome.
# Outcome order: pass, miss, message.
#
# This example is deliberately constructed, not selected by searching
# for a favorable simulation seed.

INITIAL = np.array([
    [
        [8, 5, 0],
        [0, 1, 0],
        [0, 0, 0],
    ],
    [
        [10, 0, 0],
        [0, 1, 0],
        [5, 0, 0],
    ],
    [
        [6, 2, 0],
        [0, 1, 0],
        [2, 0, 0],
    ],
    [
        [6, 1, 0],
        [1, 1, 0],
        [0, 0, 0],
    ],
], dtype=int)

SIZES = INITIAL.sum(axis=(1, 2))


# Paired joint outcome probabilities, expressed as percentages.
# These are invented data-generating processes, not Viktor estimates.

WORLD = np.array([
    [
        [55, 33, 2],
        [3, 3, 0],
        [2, 2, 0],
    ],
    [
        [55, 4, 1],
        [3, 1, 0],
        [34, 1, 1],
    ],
    [
        [70, 10, 2],
        [3, 1, 0],
        [7, 5, 2],
    ],
    [
        [68, 9, 1],
        [5, 12, 1],
        [1, 1, 2],
    ],
], dtype=float) / 100


COMMON_TABLE = np.array([
    [72, 8, 2],
    [4, 5, 1],
    [2, 1, 5],
], dtype=float) / 100

COMMON = np.repeat(COMMON_TABLE[None, :, :], len(ROUTINES), axis=0)


def validate_world(world):
    x = np.asarray(world, dtype=float)

    if x.shape != INITIAL.shape:
        raise ValueError("Unexpected joint probability table dimensions.")

    if not np.isfinite(x).all() or (x < 0).any():
        raise ValueError("Invalid probabilities.")

    if not np.allclose(x.sum(axis=(1, 2)), 1):
        raise ValueError("Each probability table must sum to one.")

    return x


def simulate(rng, world=WORLD, scale=1):
    """Draw a fresh independent sample of paired tasks."""
    world = validate_world(world)

    if not isinstance(scale, int) or scale < 1:
        raise ValueError("scale must be a positive integer.")

    return np.stack([
        rng.multinomial(
            int(n * scale), p.ravel()
        ).reshape(3, 3)
        for n, p in zip(SIZES, world)
    ])


def benchmark(sample=0, scale=1, seed=747):
    """Return a reproducible benchmark of 50 * scale tasks.

    Sample zero retains the constructed first 50 observations.
    Other sample numbers identify fresh simulated benchmarks.

    Increasing scale always retains the earlier tasks.
    """
    if not isinstance(sample, int) or sample < 0:
        raise ValueError("sample must be a nonnegative integer.")

    if not isinstance(scale, int) or scale < 1:
        raise ValueError("scale must be a positive integer.")

    tables = []

    for k, (n, p) in enumerate(zip(SIZES, WORLD)):
        rng = np.random.default_rng([seed, sample, k])

        base = INITIAL[k].copy() if sample == 0 else np.zeros((3, 3), int)

        additional = int(n * scale - base.sum())

        uniforms = rng.random(additional)

        cdf = np.cumsum(p.ravel())
        cdf[-1] = 1.0

        cells = np.searchsorted(cdf, uniforms, side="right")

        new_counts = np.bincount(
            cells, minlength=9
        ).reshape(3, 3)

        tables.append(base + new_counts)

    return np.stack(tables)


def fitted_benchmark(sample=0, scale=1, mass=1.0):
    tables = benchmark(sample, scale)

    return [
        fit(table, gap, mass=mass)
        for table, gap in zip(tables, GAPS)
    ]


def pass_counts(tables):
    x = np.asarray(tables)

    return (
        int(x[:, 0, :].sum()),
        int(x[:, :, 0].sum()),
    )
