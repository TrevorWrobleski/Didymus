"""Didymus: evidence for changing which model handles each kind of work."""

from .core import analyze, decide, paired_difference, policy_table, pool
from .scenario import SCENARIO, prefix, simulate

__all__ = ["analyze", "decide", "paired_difference", "policy_table", "pool",
           "SCENARIO", "prefix", "simulate"]
