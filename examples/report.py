"""Print the verdict table for one simulated benchmark run.

    python examples/report.py
    python examples/report.py --miss-cost 2000 --needless 1.0 --scale 2 --seed 4
"""

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from didymus import SCENARIO, analyze, policy_table, simulate  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--miss-cost", type=float, default=3000, help="credits one missed result costs")
    parser.add_argument("--needless", type=float, default=0.5, help="a needless message as a share of a missed result")
    parser.add_argument("--scale", type=int, default=1, help="benchmark size as a multiple of 42 tasks")
    parser.add_argument("--seed", type=int, default=3)
    args = parser.parse_args()

    run = simulate(np.random.default_rng(args.seed), scale=args.scale)
    result = analyze(run, args.miss_cost, args.needless)
    total_a = sum(r["passes_a"] for r in result["rows"])
    total_b = sum(r["passes_b"] for r in result["rows"])
    total_n = sum(r["n"] for r in result["rows"])

    print(f"Simulated run: {total_n} tasks. A passed {total_a}, B passed {total_b}.")
    print(f"A missed result costs {args.miss_cost:,.0f} credits; a needless message counts as "
          f"{args.needless:g} of one.\n")
    header = f"{'Kind of work':36} {'Tasks':>5} {'A/B passes':>11} {'P(switch pays)':>15} {'Net credits per 100 tasks (80%)':>36}  Verdict"
    print(header)
    print("-" * len(header))
    for r in result["rows"]:
        net = f"{r['net_per_100']:+,.0f} ({r['net_low_per_100']:+,.0f} to {r['net_high_per_100']:+,.0f})"
        verdict = r["verdict"]
        if r["more_tasks"]:
            verdict += f", about {r['more_tasks']} more tasks would settle it"
        elif r["near_break_even"]:
            verdict += ", near break-even"
        print(f"{r['kind']:36} {r['n']:>5} {r['passes_a']:>5} / {r['passes_b']:<3} {r['p_switch']:>15.2f} {net:>36}  {verdict}")

    p = result["pooled"]
    print(f"\nDoes the better model depend on the kind of work? I-squared = {p['i2']:.0%}, "
          f"Q = {p['q']:.1f} on {p['df']} df, p = {p['p_value']:.3f}.")

    switched = [k for k, m in result["rule"].items() if m == "B"]
    print("\nRule from this run:", ("B for " + ", ".join(switched) + "; A elsewhere.") if switched else "keep A everywhere.")
    table = policy_table(SCENARIO, result["rule"], args.miss_cost, args.needless)
    print("\nExpected per 100 new tasks (exact, because the data are simulated):")
    print(f"{'':28} {'Missed':>8} {'Needless':>9} {'Credits':>10} {'Net cost':>10}")
    for name in ["Always A", "Always B", "Rule from this run", "Random mix, same budget"]:
        row = table[name]
        print(f"{name:28} {row['missed']:>8.1f} {row['needless']:>9.1f} {row['credits']:>10,.0f} {row['net']:>10,.0f}")
    print(f"\nAgainst always A, the rule fixes about {table['fixes_per_100']:.1f} failed tasks per 100 "
          f"and breaks about {table['breaks_per_100']:.1f}.")


if __name__ == "__main__":
    main()
