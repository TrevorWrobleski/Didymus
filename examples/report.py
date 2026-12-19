"""Run a paired comparison on the example or a local CSV export."""

import argparse
import csv

from collections import defaultdict
from math import isfinite
from pathlib import Path

import numpy as np

from didymus.core import fit, price, break_even
from didymus.scenario import ROUTINES, benchmark


def read_csv(path, binary=False):
    labels = ("pass", "miss") if binary else ("pass", "miss", "message")
    j = len(labels)

    groups = defaultdict(list)
    seen = set()

    required = {
        "task_id", "routine", "a", "b", "cost_a", "cost_b"
    }

    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)

        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Missing required CSV columns.")

        for line, row in enumerate(reader, start=2):
            if any(
                row.get(key) is None or not row[key].strip()
                for key in required
            ):
                raise ValueError(f"Missing value on line {line}.")

            task = row["task_id"].strip()
            routine = row["routine"].strip()

            if task in seen:
                raise ValueError(f"Duplicate task ID: {task}")

            seen.add(task)

            a = row["a"].strip().lower()
            b = row["b"].strip().lower()

            if a not in labels or b not in labels:
                raise ValueError(f"Invalid outcome on line {line}.")

            ca = float(row["cost_a"])
            cb = float(row["cost_b"])

            if not all(isfinite(c) and c >= 0 for c in (ca, cb)):
                raise ValueError(f"Invalid expense on line {line}.")

            groups[routine].append(
                (labels.index(a), labels.index(b), ca - cb)
            )

    if not groups:
        raise ValueError("The benchmark is empty.")

    result = []

    for name, records in groups.items():
        table = np.zeros((j, j), dtype=int)

        for a, b, gap in records:
            table[a, b] += 1

        gap = float(np.mean([r[2] for r in records]))

        result.append((name, table, gap))

    return result


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("csv", nargs="?")
    parser.add_argument("--sample", type=int, default=0)
    parser.add_argument("--scale", type=int, default=1)
    parser.add_argument("--miss", type=float, default=6.0)
    parser.add_argument("--message", type=float, default=0.25)
    parser.add_argument("--prior", type=float, default=1.0)
    parser.add_argument("--threshold", type=float, default=0.90)
    parser.add_argument("--binary", action="store_true")

    args = parser.parse_args()

    if args.csv:
        groups = read_csv(args.csv, binary=args.binary)
    else:
        if args.binary:
            parser.error("--binary is intended for external CSV data.")

        tables = benchmark(args.sample, args.scale)

        groups = [
            (r.name, t, r.gap)
            for r, t in zip(ROUTINES, tables)
        ]

    message = 0.0 if args.binary else args.message

    print(f"Miss: {args.miss:.2f}; message: {message:.2f}")
    print(f"Total prior concentration: {args.prior:g}")
    print()

    for name, table, gap in groups:
        model = fit(table, gap, mass=args.prior)

        result = price(
            model,
            args.miss,
            message,
            threshold=args.threshold,
        )

        crossing, direction = break_even(model, message)

        print(f"{name} ({int(table.sum())} paired tasks)")
        print(f" Decision: {result.action}")
        print(f" Probability B costs less: {result.probability:.1%}")

        print(
            f" Expected net saving / 100: "
            f"{100 * result.mean:+,.2f}"
        )

        print(
            f" 80% credible interval / 100: "
            f"[{100 * result.low:,.2f}, {100 * result.high:,.2f}]"
        )

        print(
            f" Opportunity loss / 100: "
            f"A {100 * result.loss_a:,.2f}; "
            f"B {100 * result.loss_b:,.2f}"
        )

        if crossing is not None:
            print(
                f" B has lower expected cost {direction} "
                f"a miss cost of {crossing:,.2f}."
            )
        else:
            print(f" Miss-price sensitivity: {direction}")

        print()


if __name__ == "__main__":
    main()
