"""Outcome estimation and economic decisions for paired benchmarks."""

from dataclasses import dataclass
from itertools import combinations
from math import exp, isfinite, lgamma

import numpy as np


DRAWS = 25_000
DEFAULT_MISS = 6.0
DEFAULT_MESSAGE = 0.25
DEFAULT_THRESHOLD = 0.90


@dataclass(frozen=True)
class Fit:
    gap: float
    dm: float
    du: float
    draws: np.ndarray


@dataclass(frozen=True)
class Result:
    mean: float
    probability: float
    low: float
    high: float
    loss_a: float
    loss_b: float
    action: str

    @property
    def evpi(self):
        return min(self.loss_a, self.loss_b)


def validate_counts(counts):
    x = np.asarray(counts, dtype=float)

    if (
        x.ndim not in (2, 3)
        or x.shape[-1] != x.shape[-2]
        or x.shape[-1] not in (2, 3)
    ):
        raise ValueError("Expected one or more 2x2 or 3x3 count tables.")

    if (
        not np.isfinite(x).all()
        or (x < 0).any()
        or (x != np.floor(x)).any()
    ):
        raise ValueError("Counts must be finite nonnegative integers.")

    return x


def validate_mass(mass):
    if not isfinite(mass) or mass <= 0:
        raise ValueError("Prior concentration must be positive.")


def validate_prices(miss, message):
    if not all(isfinite(v) and v >= 0 for v in (miss, message)):
        raise ValueError("Failure costs must be finite and nonnegative.")


def posterior_mean(counts, mass=1.0):
    """Independent posterior mean of each paired probability table."""
    x = validate_counts(counts)
    validate_mass(mass)

    cells = x.shape[-1] ** 2
    total = x.sum(axis=(-2, -1), keepdims=True)

    return (x + mass / cells) / (total + mass)


def excess(p):
    """Excess miss and message probabilities under B.

    Rows are A outcomes. Columns are B outcomes.
    Positive differences mean B produces more failures.
    """
    p = np.asarray(p, dtype=float)

    difference = p.sum(axis=-2) - p.sum(axis=-1)
    dm = difference[..., 1]

    if p.shape[-1] == 3:
        du = difference[..., 2]
    else:
        du = np.zeros_like(dm)

    return np.stack((dm, du), axis=-1)


def expected_value(p, gap, miss=DEFAULT_MISS, message=DEFAULT_MESSAGE):
    """Net saving per task from choosing B."""
    validate_prices(miss, message)
    d = excess(p)

    return np.asarray(gap) - miss * d[..., 0] - message * d[..., 1]


def fit(counts, gap, mass=1.0, draws=DRAWS, seed=380):
    """Fit an independent paired Dirichlet model.

    Execution savings are conditioned on, not inferred here.
    The posterior sample is independent of the failure prices.
    """
    x = validate_counts(counts)
    validate_mass(mass)

    if x.ndim != 2 or x.sum() == 0:
        raise ValueError("A nonempty paired table is required.")

    if not isfinite(gap):
        raise ValueError("Execution cost difference must be finite.")

    if not isinstance(draws, int) or draws <= 0:
        raise ValueError("draws must be a positive integer.")

    if seed < 0:
        raise ValueError("seed must be nonnegative.")

    params = x.ravel() + mass / x.size

    rng = np.random.default_rng(
        [seed, x.shape[0], *[int(v) for v in x.ravel()]]
    )

    p = rng.dirichlet(params, size=draws)
    p = p.reshape((draws,) + x.shape)

    dm, du = excess(x) / (x.sum() + mass)

    return Fit(
        gap=float(gap),
        dm=float(dm),
        du=float(du),
        draws=excess(p),
    )


def value_draws(model, miss, message):
    validate_prices(miss, message)

    return (
        model.gap
        - miss * model.draws[:, 0]
        - message * model.draws[:, 1]
    )


def price(
    model,
    miss=DEFAULT_MISS,
    message=DEFAULT_MESSAGE,
    threshold=DEFAULT_THRESHOLD,
):
    """Apply economic assumptions to one fitted outcome distribution."""
    validate_prices(miss, message)

    if not 0.5 < threshold < 1:
        raise ValueError("threshold must lie between 0.5 and 1.")

    mean = model.gap - miss * model.dm - message * model.du

    if abs(mean) < 1e-12:
        mean = 0.0

    v = value_draws(model, miss, message)

    p_positive = float(np.mean(v > 0))
    p_negative = float(np.mean(v < 0))

    if mean > 0 and p_positive >= threshold:
        action = "Switch to B"
    elif mean < 0 and p_negative >= threshold:
        action = "Keep A"
    elif np.all(v == 0):
        action = "Tie"
    else:
        action = "Review"

    low, high = np.quantile(v, [0.1, 0.9])

    # Estimate the smaller opportunity loss by Monte Carlo.
    # Use the exact identity R_A - R_B = E[V] for the other.
    if mean >= 0:
        loss_b = float(np.maximum(-v, 0).mean())
        loss_a = loss_b + mean
    else:
        loss_a = float(np.maximum(v, 0).mean())
        loss_b = loss_a - mean

    return Result(
        mean=float(mean),
        probability=p_positive,
        low=float(low),
        high=float(high),
        loss_a=loss_a,
        loss_b=loss_b,
        action=action,
    )


def break_even(model, message=DEFAULT_MESSAGE):
    """Return the miss-price crossing and its direction.

    Possible directions:
        below: B has lower expected cost below the crossing
        above: B has lower expected cost above the crossing
        always_b, always_a, indifferent: no nonnegative crossing needed
    """
    validate_prices(0, message)

    intercept = model.gap - message * model.du
    slope = model.dm

    if abs(slope) < 1e-12:
        if abs(intercept) < 1e-12:
            return None, "indifferent"

        return None, "always_b" if intercept > 0 else "always_a"

    crossing = intercept / slope

    if crossing < 0:
        return None, "always_b" if slope < 0 else "always_a"

    return float(crossing), "below" if slope > 0 else "above"


def log_beta(x, y):
    return lgamma(x) + lgamma(y) - lgamma(x + y)


def directional_mean(counts, mass=1.0):
    """Bayesian model averaging for disagreement directions.

    For each unordered pair of outcomes, compare:

        H0: one shared direction probability
        H1: a different direction probability for each category

    Equal prior model probabilities are used. The probability mass of
    each unordered outcome pair remains category-specific.

    Returns posterior means only. No plug-in intervals are constructed.
    """
    x = validate_counts(counts)
    validate_mass(mass)

    if x.ndim != 3 or len(x) == 0:
        raise ValueError("Supply a collection of paired tables.")

    result = posterior_mean(x, mass)
    j = x.shape[-1]
    a = mass / (j * j)

    for i, h in combinations(range(j), 2):
        left = x[:, i, h]
        right = x[:, h, i]

        total_left = float(left.sum())
        total_right = float(right.sum())

        normalizer = log_beta(a, a)

        log_shared = (
            log_beta(a + total_left, a + total_right)
            - normalizer
        )

        log_separate = sum(
            log_beta(a + u, a + v) - normalizer
            for u, v in zip(left, right)
        )

        log_bf = log_shared - log_separate

        weight = exp(
            -float(np.logaddexp(0.0, -log_bf))
        )

        shared = (
            (a + total_left)
            / (2 * a + total_left + total_right)
        )

        separate = (a + left) / (2 * a + left + right)

        direction = weight * shared + (1 - weight) * separate

        pair_mass = result[:, i, h] + result[:, h, i]

        result[:, i, h] = pair_mass * direction
        result[:, h, i] = pair_mass * (1 - direction)

    return result
