"""Reproduce the public SWE-bench comparison.

The selected official records are cached locally. No model calls,
benchmark execution or private data are required.
"""

import argparse
import csv
import hashlib
import json

from collections import defaultdict
from dataclasses import dataclass
from math import comb, fsum, isfinite
from pathlib import Path
from urllib.request import Request, urlopen

import numpy as np

from didymus.core import (
    fit,
    price,
    expected_value,
    posterior_mean,
    directional_mean,
)

from scripts import DATA, SITE_DATA, dump, money, table


URL = (
    "https://raw.githubusercontent.com/"
    "SWE-bench/swe-bench.github.io/master/data/leaderboards.json"
)

FOLDERS = (
    "20260217_mini-v2.0.0_gemini-3-flash-high",
    "20260217_mini-v2.0.0_minimax-2-5-high",
)

CACHE = DATA / "swebench-pair.json"

PRICES = (5, 25, 50, 100)


@dataclass(frozen=True)
class Pair:
    task: str
    a: int
    b: int
    ca: float
    cb: float

    @property
    def repo(self):
        return self.task.rsplit("-", 1)[0]


@dataclass(frozen=True)
class Score:
    resolved: int
    cost: float
    fixed: int
    broken: int


def extract(raw):
    document = json.loads(raw)

    boards = [
        b for b in document["leaderboards"]
        if b["name"] == "Verified"
    ]

    if len(boards) != 1:
        raise ValueError("Expected exactly one Verified leaderboard.")

    selected = {}

    for folder in FOLDERS:
        matches = [
            r for r in boards[0]["results"]
            if r.get("folder") == folder
        ]

        if len(matches) != 1:
            raise ValueError(f"Could not uniquely identify {folder}.")

        entry = matches[0]

        if (
            entry.get("agent") != "mini-SWE-agent"
            or entry.get("mini-swe-agent_version") != "2.0.0"
        ):
            raise ValueError("Unexpected benchmark configuration.")

        selected[folder] = {
            task: {
                "resolved": details["resolved"],
                "cost": details["cost"],
            }
            for task, details in entry["per_instance_details"].items()
        }

    return {
        "source": URL,
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "runs": selected,
    }


def parse_snapshot(snapshot):
    a, b = [
        snapshot["runs"][folder]
        for folder in FOLDERS
    ]

    if set(a) != set(b):
        raise ValueError("Model results contain different issue IDs.")

    if len(a) != 500:
        raise ValueError("Expected 500 paired SWE-bench issues.")

    rows = []

    for task in sorted(a):
        ra, rb = a[task], b[task]

        if (
            type(ra["resolved"]) is not bool
            or type(rb["resolved"]) is not bool
        ):
            raise ValueError(f"Invalid resolution indicator: {task}")

        ca = float(ra["cost"])
        cb = float(rb["cost"])

        if not all(isfinite(v) and v >= 0 for v in (ca, cb)):
            raise ValueError(f"Invalid expense: {task}")

        rows.append(Pair(
            task=task,
            a=int(not ra["resolved"]),
            b=int(not rb["resolved"]),
            ca=ca,
            cb=cb,
        ))

    solved_a = sum(r.a == 0 for r in rows)
    solved_b = sum(r.b == 0 for r in rows)

    if (solved_a, solved_b) != (379, 379):
        raise ValueError(
            "Published scores have changed. Review the source records."
        )

    cost_a = fsum(r.ca for r in rows)
    cost_b = fsum(r.cb for r in rows)

    if (
        abs(cost_a - 177.9820654) > 0.01
        or abs(cost_b - 36.644993922) > 0.01
    ):
        raise ValueError(
            "Recorded costs differ from the reference submissions."
        )

    return rows


def load(source=None):
    if source is not None:
        snapshot = extract(Path(source).read_bytes())

    elif CACHE.exists():
        snapshot = json.loads(CACHE.read_text(encoding="utf-8"))

    else:
        print("Downloading official SWE-bench leaderboard records.")

        request = Request(
            URL,
            headers={"User-Agent": "Didymus benchmark analysis"},
        )

        with urlopen(request, timeout=90) as response:
            snapshot = extract(response.read())

    rows = parse_snapshot(snapshot)

    dump(CACHE, snapshot)

    print("Source SHA-256:", snapshot["source_sha256"])

    return rows


def contingency(rows):
    t = np.zeros((2, 2), dtype=int)

    for r in rows:
        t[r.a, r.b] += 1

    return t


def grouped(rows):
    result = defaultdict(list)

    for r in rows:
        result[r.repo].append(r)

    return dict(result)


def gap(rows):
    return fsum(r.ca - r.cb for r in rows) / len(rows)


def winner(t):
    """0 selects Gemini; 1 selects MiniMax.

    MiniMax wins a tie.
    """
    return int(t[0, 1] <= t[1, 0])


def choose(training, repository, prices=PRICES):
    """Select a model without access to the evaluated issue."""
    if not training:
        raise ValueError("Training data cannot be empty.")

    groups = grouped(training)

    overall = posterior_mean(contingency(training))
    overall_gap = gap(training)

    selected = {}

    for m in prices:
        selected[f"single_{m}"] = int(
            expected_value(overall, overall_gap, m, 0) > 0
        )

    if repository not in groups:
        selected["winner"] = 1

        for m in prices:
            for name in ("mean", "pooled", "guarded"):
                selected[f"{name}_{m}"] = 0

        return selected

    repos = sorted(groups)
    k = repos.index(repository)

    counts = np.stack([
        contingency(groups[r])
        for r in repos
    ])

    local = groups[repository]
    local_gap = gap(local)

    independent = fit(counts[k], local_gap)
    pooled = directional_mean(counts)[k]

    selected["winner"] = winner(counts[k])

    for m in prices:
        result = price(independent, m, 0)

        selected[f"mean_{m}"] = int(result.mean > 0)

        selected[f"pooled_{m}"] = int(
            expected_value(pooled, local_gap, m, 0) > 0
        )

        selected[f"guarded_{m}"] = int(
            result.action == "Switch to B"
        )

    return selected


def score(rows, choices):
    if len(rows) != len(choices):
        raise ValueError("Missing policy choices.")

    resolved = 0
    expenses = []
    fixed = 0
    broken = 0

    for row, choice in zip(rows, choices):
        if choice not in (0, 1):
            raise ValueError("Invalid model choice.")

        outcome = row.a if choice == 0 else row.b
        cost = row.ca if choice == 0 else row.cb

        resolved += int(outcome == 0)
        expenses.append(cost)

        fixed += int(row.b == 1 and outcome == 0)
        broken += int(row.b == 0 and outcome == 1)

    return Score(
        resolved=resolved,
        cost=fsum(expenses),
        fixed=fixed,
        broken=broken,
    )


def conditional_distribution(disagreements, wins_a):
    """Exact distribution of apparent in-sample improvement.

    State (w, g) stores the number of allocations with w Gemini-only
    successes and g additional resolutions after choosing by repository.
    """
    sizes = [int(d) for d in disagreements]
    total = sum(sizes)

    if any(d < 0 for d in sizes) or not 0 <= wins_a <= total:
        raise ValueError("Invalid disagreement margins.")

    states = {(0, 0): 1}

    for d in sizes:
        updated = defaultdict(int)

        for (w, g), multiplicity in states.items():
            for x in range(min(d, wins_a - w) + 1):
                improvement = max(2*x - d, 0)

                updated[
                    (w + x, g + improvement)
                ] += multiplicity * comb(d, x)

        states = updated

    counts = {
        g: count
        for (w, g), count in states.items()
        if w == wins_a
    }

    denominator = comb(total, wins_a)

    if sum(counts.values()) != denominator:
        raise ArithmeticError("Conditional distribution failed to normalize.")

    return {
        g: count / denominator
        for g, count in sorted(counts.items())
    }


def evaluate(rows):
    groups = grouped(rows)

    full_tables = {
        name: contingency(group)
        for name, group in groups.items()
    }

    retrospective = [
        winner(full_tables[row.repo])
        for row in rows
    ]

    predictions = []

    for i, row in enumerate(rows):
        training = rows[:i] + rows[i+1:]
        predictions.append(choose(training, row.repo))

    policies = {
        "gemini": [0] * len(rows),
        "minimax": [1] * len(rows),
        "retrospective": retrospective,
    }

    for name in predictions[0]:
        policies[name] = [p[name] for p in predictions]

    scores = {
        name: score(rows, choices)
        for name, choices in policies.items()
    }

    d = [
        int(t[0, 1] + t[1, 0])
        for t in full_tables.values()
    ]

    w = sum(int(t[0, 1]) for t in full_tables.values())

    distribution = conditional_distribution(d, w)

    DATA.mkdir(parents=True, exist_ok=True)

    with (DATA / "choices.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.writer(f)

        writer.writerow([
            "task_id", "repository",
            "gemini_resolved", "minimax_resolved",
            "gemini_cost", "minimax_cost",
            *policies.keys(),
        ])

        for i, row in enumerate(rows):
            writer.writerow([
                row.task,
                row.repo,
                1 - row.a,
                1 - row.b,
                row.ca,
                row.cb,
                *[
                    "Gemini" if choices[i] == 0 else "MiniMax"
                    for choices in policies.values()
                ],
            ])

    return scores, distribution


def build(source=None):
    rows = load(source)
    scores, distribution = evaluate(rows)

    baseline = scores["minimax"]
    retrospective = scores["retrospective"]
    held = scores["winner"]

    main_rows = []

    for label, name in (
        ("Always Gemini", "gemini"),
        ("Always MiniMax", "minimax"),
        ("Choose by repository, in sample", "retrospective"),
        ("Choose by repository, held out", "winner"),
    ):
        r = scores[name]

        main_rows.append([
            label,
            r.resolved,
            money(r.cost),
            r.fixed,
            r.broken,
        ])

    main = table(
        "SWE-bench Verified: 500 issues. Gains and losses are "
        "relative to always using MiniMax.",
        [
            "Rule",
            "Resolved",
            "Cost",
            "Gained",
            "Lost",
        ],
        main_rows,
    )

    apparent_gain = retrospective.resolved - baseline.resolved
    actual_gain = held.resolved - baseline.resolved
    extra_cost = held.cost - baseline.cost

    interpretation = (
        f"Choosing and evaluating the rule on the same observations "
        f"produces {apparent_gain} additional resolutions. Leaving each "
        f"issue out when choosing its model produces a net change of "
        f"{actual_gain:+d}. The latter rule resolves {held.fixed} issues "
        f"that MiniMax misses and fails on {held.broken} that MiniMax resolves."
    )

    if actual_gain > 0 and extra_cost > 0:
        interpretation += (
            f" The additional expenditure is {money(extra_cost)}, "
            f"or {money(extra_cost / actual_gain)} per net additional "
            f"resolution, if all resolutions are valued equally."
        )
    else:
        interpretation += (
            f" The difference in expenditure is "
            f"{money(extra_cost, True)}."
        )

    expected_gain = fsum(
        g * prob for g, prob in distribution.items()
    )

    tail = fsum(
        prob
        for g, prob in distribution.items()
        if g >= apparent_gain
    )

    null_result = (
        f"The expected apparent improvement is "
        f"{expected_gain:.2f} issues. An improvement of "
        f"{apparent_gain} issues or more occurs in "
        f"{tail:.1%} of the possible allocations, weighted by "
        f"their conditional probabilities."
    )

    priced_rows = []

    for m in PRICES:
        row = [money(m)]

        for name in (
            f"single_{m}",
            "winner",
            f"mean_{m}",
            f"pooled_{m}",
            f"guarded_{m}",
        ):
            result = scores[name]

            saving = (
                baseline.cost - result.cost
                + m * (result.resolved - baseline.resolved)
            )

            row.append(money(saving, True))

        priced_rows.append(row)

    priced = table(
        "Leave-one-out net savings over 500 issues, "
        "relative to always using MiniMax.",
        [
            "Cost per unresolved issue",
            "One default",
            "More resolutions",
            "Expected cost",
            "Pooling",
            "90% rule",
        ],
        priced_rows,
    )

    dump(
        SITE_DATA / "swebench.json",
        {
            "main": main,
            "priced": priced,
            "interpretation": interpretation,
            "null_result": null_result,
            "null_distribution": distribution,
        },
    )

    print()
    print("Public SWE-bench comparison")

    for r in main_rows:
        print(" | ".join(map(str, r)))

    print()
    print(interpretation)
    print(null_result)

    for r in priced_rows:
        print(" | ".join(map(str, r)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path)
    args = parser.parse_args()

    build(args.source)
