"""Paired model comparisons."""

from .core import (
    fit,
    price,
    excess,
    expected_value,
    posterior_mean,
    directional_mean,
    break_even,
)

from .scenario import (
    ROUTINES,
    GAPS,
    VOLUMES,
    WORLD,
    COMMON,
    benchmark,
)
