"""Statistics for one decision: should a kind of work move from model A to model B?

Outcome codes for each attempt:
    0 = pass
    1 = missed result (the work was incomplete or wrong)
    2 = needless message (the model acted or spoke when it should not have)
"""

from math import ceil, sqrt

import numpy as np
from scipy.stats import chi2, norm

PASS, MISSED, NEEDLESS = 0, 1, 2
Z90 = norm.ppf(0.9)


def failure_weights(outcomes, needless_weight):
    """Weighted failure per attempt: 0 for a pass, 1 for a missed result, w for a needless message."""
    outcomes = np.asarray(outcomes)
    return np.where(outcomes == MISSED, 1.0, np.where(outcomes == NEEDLESS, needless_weight, 0.0))


def paired_difference(out_a, out_b, needless_weight):
    """Weighted failures avoided per task by using B instead of A, on the same tasks.

    Positive values favor B. Half a task that only A fails and half a task that only
    B fails are added, which keeps the variance positive in small groups and shrinks
    the estimate slightly toward no difference.
    """
    x = failure_weights(out_a, needless_weight) - failure_weights(out_b, needless_weight)
    n = len(x)
    n_eff = n + 1
    mean = x.sum() / n_eff
    var_task = (np.square(x).sum() + 1.0) / n_eff - mean**2
    return {
        "n": n,
        "mean": mean,
        "var": var_task / n_eff,
        "var_task": var_task,
        "passes_a": int(np.sum(np.asarray(out_a) == PASS)),
        "passes_b": int(np.sum(np.asarray(out_b) == PASS)),
    }


def regime_summary(means, variances):
    """Cochran's Q, I-squared and the Q-test p-value: how much of the spread in the gap
    between kinds of work is larger than noise would produce."""
    means = np.asarray(means, dtype=float)
    w = 1.0 / np.asarray(variances, dtype=float)
    mu_fixed = np.sum(w * means) / np.sum(w)
    q = float(np.sum(w * (means - mu_fixed) ** 2))
    df = len(means) - 1
    i2 = max(0.0, (q - df) / q) if q > 0 else 0.0
    p_value = float(chi2.sf(q, df)) if df > 0 else 1.0
    return {"q": q, "df": df, "i2": i2, "p_value": p_value}


def pool(means, variances, tau_max=2.0, grid=241):
    """Partial pooling across kinds of work, averaging over the between-kind spread tau.

    Model: estimate_k ~ N(delta_k, s_k^2), delta_k ~ N(mu, tau^2), flat prior on mu,
    uniform prior on tau in [0, tau_max]. Conditional on tau the posterior for each
    delta_k is normal; the result is a mixture over a grid of tau values. Plugging in a
    single estimate of tau instead understates uncertainty when there are few kinds of
    work, because the estimate is often exactly zero.
    """
    means = np.asarray(means, dtype=float)
    s2 = np.asarray(variances, dtype=float)
    taus = np.linspace(0.0, tau_max, grid)
    log_post = np.empty(grid)
    m = np.empty((grid, len(means)))
    v = np.empty((grid, len(means)))
    shrink = np.empty((grid, len(means)))
    for g, tau in enumerate(taus):
        w = 1.0 / (s2 + tau**2)
        mu = np.sum(w * means) / np.sum(w)
        var_mu = 1.0 / np.sum(w)
        log_post[g] = 0.5 * np.sum(np.log(w)) + 0.5 * np.log(var_mu) - 0.5 * np.sum(w * (means - mu) ** 2)
        b = s2 / (s2 + tau**2)
        shrink[g] = b
        m[g] = (1 - b) * means + b * mu
        v[g] = (1 - b) * s2 + b**2 * var_mu
    weights = np.exp(log_post - log_post.max())
    weights /= weights.sum()
    post_mean = weights @ m
    post_var = weights @ (v + m**2) - post_mean**2
    cdf = np.cumsum(weights)
    return {
        "taus": taus,
        "tau_weights": weights,
        "tau_median": float(taus[np.searchsorted(cdf, 0.5)]),
        "cond_mean": m,
        "cond_var": v,
        "post_mean": post_mean,
        "post_var": post_var,
        "shrink": weights @ shrink,
        **regime_summary(means, s2),
    }


def decide(pooled, k, var_task, credit_per_miss, credits_saved, threshold=0.9, cap=150):
    """Price the switch for kind of work k and return the verdict.

    Net value of switching, per task, in credits: lambda * delta + S, where delta is the
    weighted failures avoided per task by B, lambda is what one missed result costs, and
    S is the credits B saves per task. The probability is exact under the tau mixture;
    the interval and the projection use the mixture's mean and variance.
    """
    lam = credit_per_miss
    mean = pooled["post_mean"][k]
    var = pooled["post_var"][k]
    net = lam * mean + credits_saved
    if lam == 0:
        p_switch = 1.0 if credits_saved > 0 else (0.5 if credits_saved == 0 else 0.0)
    else:
        z = (lam * pooled["cond_mean"][:, k] + credits_saved) / (lam * np.sqrt(pooled["cond_var"][:, k]))
        p_switch = float(pooled["tau_weights"] @ norm.cdf(z))

    if p_switch >= threshold:
        verdict = "Switch to B"
    elif p_switch <= 1 - threshold:
        verdict = "Keep A"
    else:
        verdict = "Too close to call"

    more_tasks = None
    near_break_even = False
    if verdict == "Too close to call":
        target_sd = abs(mean + credits_saved / lam) / norm.ppf(threshold)
        extra = np.inf if target_sd <= 0 else var_task * (1.0 / target_sd**2 - 1.0 / var)
        if extra > cap:
            near_break_even = True
        else:
            more_tasks = max(1, ceil(extra))

    half = Z90 * lam * sqrt(var)
    return {
        "p_switch": p_switch,
        "verdict": verdict,
        "net_per_100": 100 * net,
        "net_low_per_100": 100 * (net - half),
        "net_high_per_100": 100 * (net + half),
        "more_tasks": more_tasks,
        "near_break_even": near_break_even,
    }


def analyze(run, credit_per_miss, needless_weight, threshold=0.9):
    """Run the full comparison on one simulated (or real) benchmark run."""
    pairs = [paired_difference(r["a"], r["b"], needless_weight) for r in run]
    pooled = pool([p["mean"] for p in pairs], [p["var"] for p in pairs])
    rows = []
    for i, (r, p) in enumerate(zip(run, pairs)):
        saved = r["credits_a"] - r["credits_b"]
        d = decide(pooled, i, p["var_task"], credit_per_miss, saved, threshold)
        rows.append({"kind": r["kind"], **p, "credits_saved": saved,
                     "post_mean": pooled["post_mean"][i], "post_var": pooled["post_var"][i], **d})
    rule = {r["kind"]: ("B" if r["verdict"] == "Switch to B" else "A") for r in rows}
    return {"rows": rows, "pooled": pooled, "rule": rule}


def joint_fail_pass(p_pass_x, p_pass_y, shared):
    """P(X fails and Y passes) when a share of tasks use a common difficulty draw."""
    comonotone = max(0.0, p_pass_y - p_pass_x)
    independent = (1 - p_pass_x) * p_pass_y
    return shared * comonotone + (1 - shared) * independent


def policy_table(scenario, rule, credit_per_miss, needless_weight, shared=0.5):
    """Expected results per 100 new tasks for four policies, using the true probabilities.

    Policies: always A, always B, the rule, and a random mix of A and B that spends
    the same credits as the rule. Also returns failures the rule fixes and introduces
    compared with always A.
    """
    total = sum(s["n"] for s in scenario)
    share = [s["n"] / total for s in scenario]

    def per_task(model, s):
        p = s["probs_" + model.lower()]
        return {"missed": p[1], "needless": p[2], "credits": s["credits_" + model.lower()]}

    def summarize(choice_by_kind):
        out = {"missed": 0.0, "needless": 0.0, "credits": 0.0}
        for s, sh in zip(scenario, share):
            t = per_task(choice_by_kind(s), s)
            for key in out:
                out[key] += sh * t[key]
        return out

    always_a = summarize(lambda s: "A")
    always_b = summarize(lambda s: "B")
    ruled = summarize(lambda s: rule[s["kind"]])

    span = always_b["credits"] - always_a["credits"]
    q = 0.0 if span == 0 else min(1.0, max(0.0, (ruled["credits"] - always_a["credits"]) / span))
    mixed = {key: (1 - q) * always_a[key] + q * always_b[key] for key in always_a}

    def with_net(d):
        net = credit_per_miss * (d["missed"] + needless_weight * d["needless"]) + d["credits"]
        return {key: 100 * value for key, value in {**d, "net": net}.items()}

    fixes = breaks = 0.0
    for s, sh in zip(scenario, share):
        if rule[s["kind"]] == "B":
            fixes += sh * joint_fail_pass(s["probs_a"][0], s["probs_b"][0], shared)
            breaks += sh * joint_fail_pass(s["probs_b"][0], s["probs_a"][0], shared)

    return {
        "Always A": with_net(always_a),
        "Always B": with_net(always_b),
        "Rule from this run": with_net(ruled),
        "Random mix, same budget": with_net(mixed),
        "share_to_b_in_mix": q,
        "fixes_per_100": 100 * fixes,
        "breaks_per_100": 100 * breaks,
    }
