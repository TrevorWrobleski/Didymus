"""When does pooling across kinds of work help?

Compares the pooled method with a per-kind analysis that ignores the other kinds, in two
simulated worlds: one where the better model depends strongly on the kind of work (the
demo scenario) and one where B is slightly worse everywhere. Regret is the extra net cost,
per 100 new tasks, of the chosen rule compared with the best rule given the true numbers.

    python scripts/pooling_check.py
"""

import sys
from pathlib import Path

import numpy as np
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from didymus import SCENARIO, analyze, paired_difference, simulate  # noqa: E402

WEAK = [dict(s) for s in SCENARIO]
for s, (pa, pb) in zip(WEAK, [((0.84, 0.10, 0.06), (0.78, 0.16, 0.06)),
                               ((0.82, 0.10, 0.08), (0.76, 0.16, 0.08)),
                               ((0.80, 0.12, 0.08), (0.75, 0.17, 0.08)),
                               ((0.80, 0.12, 0.08), (0.72, 0.20, 0.08))]):
    s["probs_a"], s["probs_b"] = pa, pb

SETTINGS = [(1000, 1.0), (2000, 0.5), (3000, 0.5), (3000, 1.0), (4000, 0.5)]


def true_net(s, lam, w):
    fail_a = s["probs_a"][1] + w * s["probs_a"][2]
    fail_b = s["probs_b"][1] + w * s["probs_b"][2]
    return lam * (fail_a - fail_b) + s["credits_a"] - s["credits_b"]


def unpooled_probabilities(run, lam, w):
    out = []
    for r in run:
        p = paired_difference(r["a"], r["b"], w)
        saved = r["credits_a"] - r["credits_b"]
        out.append(float(norm.cdf((lam * p["mean"] + saved) / (lam * np.sqrt(p["var"])))))
    return out


def plugin_probabilities(run, lam, w):
    """Same model, but with a single DerSimonian-Laird estimate of tau plugged in."""
    pairs = [paired_difference(r["a"], r["b"], w) for r in run]
    means = np.array([p["mean"] for p in pairs])
    s2 = np.array([p["var"] for p in pairs])
    wt = 1 / s2
    mu_fixed = np.sum(wt * means) / np.sum(wt)
    q = np.sum(wt * (means - mu_fixed) ** 2)
    c = np.sum(wt) - np.sum(wt**2) / np.sum(wt)
    tau2 = max(0.0, (q - (len(means) - 1)) / c)
    w_re = 1 / (s2 + tau2)
    mu = np.sum(w_re * means) / np.sum(w_re)
    shrink = s2 / (s2 + tau2)
    m = (1 - shrink) * means + shrink * mu
    v = (1 - shrink) * s2 + shrink**2 / np.sum(w_re)
    saved = np.array([r["credits_a"] - r["credits_b"] for r in run])
    return norm.cdf((lam * m + saved) / (lam * np.sqrt(v)))


def research_false_switch(reps=400, lam=3000, w=0.5):
    """How often each version tells research to switch at 42 tasks, when switching is worse."""
    counts = {"plug-in tau": 0, "averaged over tau": 0}
    rng = np.random.default_rng(2026)
    for _ in range(reps):
        run = simulate(rng)
        counts["plug-in tau"] += plugin_probabilities(run, lam, w)[0] >= 0.9
        counts["averaged over tau"] += analyze(run, lam, w)["rows"][0]["p_switch"] >= 0.9
    return {k: v / reps for k, v in counts.items()}


def check(scenario, method, reps=200):
    regret = wrong = decisive = calls = 0
    for lam, w in SETTINGS:
        nets = [true_net(s, lam, w) for s in scenario]
        shares = [s["n"] / sum(t["n"] for t in scenario) for s in scenario]
        for scale in (1, 2):
            rng = np.random.default_rng(2027)
            for _ in range(reps):
                run = simulate(rng, scenario, scale)
                if method == "pooled":
                    probs = [r["p_switch"] for r in analyze(run, lam, w)["rows"]]
                else:
                    probs = unpooled_probabilities(run, lam, w)
                for k, p in enumerate(probs):
                    calls += 1
                    if (p >= 0.9) != (nets[k] > 0):
                        regret += shares[k] * 100 * abs(nets[k])
                    if p >= 0.9 or p <= 0.1:
                        decisive += 1
                        wrong += (p >= 0.9 and nets[k] < 0) or (p <= 0.1 and nets[k] > 0)
    runs = len(SETTINGS) * 2 * reps
    return regret / runs, wrong / max(decisive, 1), decisive / calls


if __name__ == "__main__":
    false_switch = research_false_switch()
    print("Research told to switch at 42 tasks (a missed result costs 3,000 credits, a needless message half):")
    for name, rate in false_switch.items():
        print(f"  {name:18} {rate:.0%}")
    print()
    print(f"{'World':34} {'Method':10} {'Regret per 100 tasks':>21} {'Wrong when decisive':>20} {'Decisive':>9}")
    for name, scenario in [("Better model depends on the work", SCENARIO), ("B slightly worse everywhere", WEAK)]:
        for method in ("pooled", "unpooled"):
            regret, wrong, decisive = check(scenario, method)
            print(f"{name:34} {method:10} {regret:>21,.0f} {wrong:>20.1%} {decisive:>9.0%}")
