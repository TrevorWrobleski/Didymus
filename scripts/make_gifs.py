"""Render the animations in assets/.

    python scripts/make_gifs.py

Writes four GIFs, a still PNG of each final frame (used when a reader has asked their
system to reduce motion), and assets/preview.png for link previews. For the site's
typeface, put Literata.ttf (free from Google Fonts) in scripts/; otherwise a default
serif is used.
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from didymus import SCENARIO, analyze, simulate  # noqa: E402
from didymus.core import decide, paired_difference, pool  # noqa: E402
from didymus.scenario import SHARED_DIFFICULTY  # noqa: E402

ASSETS = ROOT / "assets"

INK = "#1E2B33"
MUTED = "#5E6B73"
RULE = "#D3D9DD"
PAPER = "#FFFFFF"
A_COLOR = "#2F5D7C"
B_COLOR = "#B8741A"
OPEN = "#8C969D"
A_TINT = "#E3ECF2"
B_TINT = "#F5E9D7"

for candidate in [ROOT / "scripts" / "Literata.ttf", Path.home() / "fonts" / "Literata.ttf"]:
    if candidate.exists():
        font_manager.fontManager.addfont(str(candidate))
        plt.rcParams["font.family"] = "Literata"
        break
else:
    plt.rcParams["font.family"] = "serif"

plt.rcParams.update({
    "figure.facecolor": PAPER,
    "axes.facecolor": PAPER,
    "axes.edgecolor": RULE,
    "axes.labelcolor": MUTED,
    "text.color": INK,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

VERDICT_COLOR = {"Switch to B": B_COLOR, "Keep A": A_COLOR, "Too close to call": OPEN}
VERDICT_TEXT = {"Switch to B": "#9C6214", "Keep A": A_COLOR, "Too close to call": "#66717A"}
SHORT = {
    "Research across months of history": "Research across\nmonths of history",
    "Scheduled syncs": "Scheduled syncs",
    "Status questions": "Status questions",
    "Stale-instruction cleanup": "Stale-instruction\ncleanup",
}


def frame_image(fig):
    fig.canvas.draw()
    rgba = np.asarray(fig.canvas.buffer_rgba())
    return Image.fromarray(rgba[..., :3].copy())


def save_gif(frames, durations, name, still=None):
    palette = frames[-1].quantize(colors=96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    quantized = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    path = ASSETS / f"{name}.gif"
    quantized[0].save(path, save_all=True, append_images=quantized[1:], duration=durations, loop=0, optimize=True)
    (still or frames[-1]).save(ASSETS / f"{name}.png", optimize=True)
    print(f"{path.name}: {len(frames)} frames, {path.stat().st_size / 1024:.0f} KB")


def footer(fig, text, y=0.035):
    return fig.text(0.04, y, text, color=MUTED, fontsize=10.5, ha="left", va="bottom")


# 1. Rerun noise ---------------------------------------------------------------------------

def rerun_noise(reruns=30, n=42, p=0.76, seed=14):
    rng = np.random.default_rng(seed)
    equal = [{"kind": "all", "n": n, "credits_a": 0, "credits_b": 0,
              "probs_a": (p, 1 - p, 0.0), "probs_b": (p, 1 - p, 0.0)}]
    results = []
    for _ in range(reruns):
        r = simulate(rng, equal)[0]
        results.append((int(np.sum(r["a"] == 0)), int(np.sum(r["b"] == 0))))
    sd_gap = np.sqrt(n * 2 * p * (1 - p) * (1 - SHARED_DIFFICULTY))

    frames, durations = [], []
    flips = 0
    previous = None
    for i in range(reruns):
        a, b = results[i]
        winner = "A" if a > b else ("B" if b > a else "tie")
        if previous is not None and winner != previous and winner != "tie":
            flips += 1
        if winner != "tie":
            previous = winner

        fig = plt.figure(figsize=(8, 4.5), dpi=100)
        fig.text(0.04, 0.92, "Two models with the same true pass rate, rerun on the same 42 tasks",
                 fontsize=13.5, color=INK)
        ax1 = fig.add_axes([0.14, 0.38, 0.28, 0.36])
        ax1.barh([1, 0], [a, b], color=[A_COLOR, B_COLOR], height=0.55)
        ax1.set_xlim(0, 42)
        ax1.set_yticks([1, 0], ["Model A", "Model B"])
        ax1.tick_params(axis="y", length=0, labelsize=11.5)
        ax1.set_xticks([0, 14, 28, 42])
        for y, v in [(1, a), (0, b)]:
            ax1.text(v + 0.8, y, f"{v}", va="center", fontsize=11.5, color=INK)
        ax1.spines["left"].set_visible(False)
        ax1.set_title(f"Rerun {i + 1} of {reruns}", loc="left", fontsize=11.5, color=MUTED, pad=8)
        call = {"A": ("More passes: A", A_COLOR), "B": ("More passes: B", B_COLOR), "tie": ("More passes: tie", OPEN)}[winner]
        fig.text(0.14, 0.24, call[0], color=call[1], fontsize=12)
        inside = abs(b - a) <= 2 * sd_gap
        fig.text(0.14, 0.18, "Gap is inside the noise range" if inside else "Gap is outside the noise range",
                 color=MUTED, fontsize=11)

        ax2 = fig.add_axes([0.56, 0.25, 0.4, 0.5])
        ax2.axhspan(-2 * sd_gap, 2 * sd_gap, color="#EEF1F3", zorder=0)
        ax2.axhline(0, color=RULE, lw=1, zorder=1)
        xs = np.arange(1, i + 2)
        gaps = np.array([r[1] - r[0] for r in results[: i + 1]])
        ax2.scatter(xs[:-1], gaps[:-1], s=22, color=OPEN, zorder=2)
        current_color = {"A": A_COLOR, "B": B_COLOR, "tie": OPEN}[winner]
        ax2.scatter(xs[-1:], gaps[-1:], s=60, color=current_color, zorder=3)
        ax2.set_xlim(0, reruns + 1)
        ax2.set_ylim(-9, 9)
        ax2.set_xlabel("Rerun")
        ax2.set_ylabel("Passes, B minus A")
        ax2.set_yticks([-8, -4, 0, 4, 8])
        ax2.set_title("Shaded: 95% range if the models are equal", loc="left",
                      fontsize=9.5, color=MUTED, pad=8)
        footer(fig, f"True pass rate 76% for both. The model with more passes has changed {flips} "
                    f"time{'s' if flips != 1 else ''} so far.")
        frames.append(frame_image(fig))
        durations.append(650)
        plt.close(fig)
    durations[-1] = 4000
    save_gif(frames, durations, "rerun_noise")


# 2. Regimes and pooling -------------------------------------------------------------------

WEAK = [dict(s) for s in SCENARIO]
for s, (pa, pb) in zip(WEAK, [((0.84, 0.10, 0.06), (0.78, 0.16, 0.06)),
                               ((0.82, 0.10, 0.08), (0.76, 0.16, 0.08)),
                               ((0.80, 0.12, 0.08), (0.75, 0.17, 0.08)),
                               ((0.80, 0.12, 0.08), (0.72, 0.20, 0.08))]):
    s["probs_a"], s["probs_b"] = pa, pb


def forest_data(scenario, seed):
    run = simulate(np.random.default_rng(seed), scenario)
    pairs = [paired_difference(r["a"], r["b"], 1.0) for r in run]
    pooled = pool([p["mean"] for p in pairs], [p["var"] for p in pairs])
    raw_m = np.array([p["mean"] for p in pairs])
    raw_h = 1.2816 * np.sqrt([p["var"] for p in pairs])
    pool_m = pooled["post_mean"]
    pool_h = 1.2816 * np.sqrt(pooled["post_var"])
    overall = float(pooled["tau_weights"] @ pooled["cond_mean"].mean(axis=1))
    return run, raw_m, raw_h, pool_m, pool_h, pooled, overall


def draw_forest(fig, run, m, h, overall, title, stage, note):
    fig.text(0.04, 0.92, title, fontsize=13.5, color=INK)
    fig.text(0.04, 0.855, stage, fontsize=11, color=MUTED)
    ax = fig.add_axes([0.3, 0.26, 0.64, 0.55])
    ax.axvline(0, color=RULE, lw=1)
    ax.axvline(100 * overall, color=MUTED, lw=1, ls=(0, (4, 3)))
    ys = np.arange(len(run))[::-1]
    for y, r, mm, hh in zip(ys, run, m, h):
        color = B_COLOR if mm - hh > 0 else (A_COLOR if mm + hh < 0 else INK)
        ax.plot([100 * (mm - hh), 100 * (mm + hh)], [y, y], color=color, lw=2, solid_capstyle="butt")
        ax.scatter([100 * mm], [y], marker="s", s=14 + 5 * r["n"], color=color, zorder=3)
    ax.set_yticks(ys, [f"{SHORT[r['kind']]}  ({r['n']} tasks)".replace("\n", "\n") for r in run])
    ax.tick_params(axis="y", length=0, labelsize=10.5)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(-75, 75)
    ax.set_ylim(-0.7, len(run) - 0.3)
    ax.set_xlabel("Pass-rate gap, B minus A, in points (80% intervals)")
    ax.text(-74, len(run) - 0.45, "A better", fontsize=10, color=A_COLOR, va="bottom")
    ax.text(74, len(run) - 0.45, "B better", fontsize=10, color=B_COLOR, va="bottom", ha="right")
    ax.text(100 * overall + 1.5, -0.62, "overall", fontsize=9.5, color=MUTED, va="bottom")
    footer(fig, note)


def regimes_pooling():
    frames, durations, phase_ends = [], [], []
    phases = [
        (SCENARIO, 23, "When the better model depends on the kind of work"),
        (WEAK, 21, "When it does not"),
    ]
    steps = 14
    for scenario, seed, title in phases:
        run, raw_m, raw_h, pool_m, pool_h, pooled, overall = forest_data(scenario, seed)
        i2, p_value = pooled["i2"], pooled["p_value"]
        p_text = "p < 0.01" if p_value < 0.01 else f"p = {p_value:.2f}"
        if i2 > 0.5:
            note = (f"I\u00b2 = {i2:.0%} ({p_text}): most of the spread is more than noise. "
                    "Each kind keeps most of its own estimate.")
        else:
            note = (f"I\u00b2 = {i2:.0%} ({p_text}): the spread is about what noise produces. "
                    "Kinds are pulled toward the overall gap.")
        schedule = [0.0] * 4 + list(np.linspace(0, 1, steps)) + [1.0] * 6
        for j, t in enumerate(schedule):
            m = (1 - t) * raw_m + t * pool_m
            h = (1 - t) * raw_h + t * pool_h
            stage = "Each kind on its own" if t == 0 else ("Partially pooled" if t == 1 else "Pooling")
            fig = plt.figure(figsize=(8, 4.5), dpi=100)
            draw_forest(fig, run, m, h, overall, title, stage, note if t == 1 else " ")
            frames.append(frame_image(fig))
            durations.append(900 if t in (0.0, 1.0) else 110)
            plt.close(fig)
        durations[-1] = 3500
        phase_ends.append(frames[-1])
    save_gif(frames, durations, "regimes_pooling", still=phase_ends[0])

    run, raw_m, raw_h, pool_m, pool_h, pooled, overall = forest_data(SCENARIO, 23)
    fig = plt.figure(figsize=(12, 6.3), dpi=100)
    fig.text(0.04, 0.9, "Didymus", fontsize=30, color=INK)
    fig.text(0.04, 0.83, "Which AI model should handle which kind of work, and how sure can you be?",
             fontsize=15, color=MUTED)
    ax = fig.add_axes([0.3, 0.14, 0.64, 0.58])
    ax.axvline(0, color=RULE, lw=1)
    ys = np.arange(len(run))[::-1]
    for y, r, mm, hh in zip(ys, run, pool_m, pool_h):
        color = B_COLOR if mm - hh > 0 else (A_COLOR if mm + hh < 0 else INK)
        ax.plot([100 * (mm - hh), 100 * (mm + hh)], [y, y], color=color, lw=3)
        ax.scatter([100 * mm], [y], marker="s", s=30 + 8 * r["n"], color=color, zorder=3)
    ax.set_yticks(ys, [SHORT[r["kind"]] for r in run])
    ax.tick_params(axis="y", length=0, labelsize=14)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(-75, 75)
    ax.set_xlabel("Pass-rate gap, B minus A (percentage points)", fontsize=12)
    fig.savefig(ASSETS / "preview.png", facecolor=PAPER)
    plt.close(fig)
    print("preview.png written")


# 3. Pricing -------------------------------------------------------------------------------

def pricing(seed=3, scale=2, needless=0.5):
    run = simulate(np.random.default_rng(seed), scale=scale)
    pairs = [paired_difference(r["a"], r["b"], needless) for r in run]
    pooled = pool([p["mean"] for p in pairs], [p["var"] for p in pairs])
    lams = np.linspace(0, 8000, 161)
    frames, durations = [], []
    sweep = list(np.linspace(0, 8000, 41))
    for lam_now in sweep:
        fig = plt.figure(figsize=(8, 4.5), dpi=100)
        fig.text(0.04, 0.93, "The verdict depends on what a failed task costs you", fontsize=13.5, color=INK)
        fig.text(0.04, 0.875, f"A missed result costs {lam_now:,.0f} credits", fontsize=11, color=MUTED)
        for k, r in enumerate(run):
            row, col = divmod(k, 2)
            ax = fig.add_axes([0.12 + col * 0.46, 0.5 - row * 0.36, 0.39, 0.25])
            saved = r["credits_a"] - r["credits_b"]
            mean = pooled["post_mean"][k]
            sd = np.sqrt(pooled["post_var"][k])
            net = lams * mean + saved
            half = 1.2816 * lams * sd
            ax.axhspan(0, 2000, color=B_TINT, zorder=0)
            ax.axhspan(-2000, 0, color=A_TINT, zorder=0)
            ax.fill_between(lams, net - half, net + half, color=INK, alpha=0.12, lw=0)
            ax.plot(lams, net, color=INK, lw=1.6)
            ax.axhline(0, color=MUTED, lw=0.8)
            ax.axvline(lam_now, color=INK, lw=1, ls=(0, (2, 2)))
            ax.set_xlim(0, 8000)
            ax.set_ylim(-1500, 1500)
            ax.set_xticks([0, 4000, 8000], ["0", "4,000", "8,000"] if row == 1 else ["", "", ""])
            ax.set_yticks([-1000, 0, 1000], ["-1,000", "0", "+1,000"] if col == 0 else ["", "", ""])
            ax.tick_params(labelsize=9)
            d = decide(pooled, k, pairs[k]["var_task"], lam_now, saved)
            ax.set_title(r["kind"], loc="left", fontsize=10.5, color=INK, pad=4)
            ax.text(1.0, 1.04, d["verdict"], transform=ax.transAxes, ha="right", va="bottom",
                    fontsize=10.5, color=VERDICT_TEXT[d["verdict"]])
        fig.text(0.012, 0.36, "Net credits per task if switched to B", rotation=90, fontsize=10, color=MUTED, va="center")
        footer(fig, "Above zero, switching pays. Shaded band: 80% interval. "
                    "A needless message counts as half a missed result.", y=0.02)
        frames.append(frame_image(fig))
        durations.append(260)
        plt.close(fig)
    durations[0] = 1500
    durations[-1] = 3500
    save_gif(frames, durations, "pricing")


# 4. Evidence accumulates ------------------------------------------------------------------

def evidence(seed=47, lam=3000, needless=0.5):
    long_run = simulate(np.random.default_rng(seed), scale=6)
    scales = np.round(np.arange(1, 6.01, 0.25), 2)
    frames, durations = [], []
    for s in scales:
        run = []
        for r, base in zip(long_run, SCENARIO):
            n = int(round(base["n"] * s))
            run.append({**r, "n": n, "a": r["a"][:n], "b": r["b"][:n]})
        res = analyze(run, lam, needless)
        total = sum(r["n"] for r in run)

        fig = plt.figure(figsize=(8, 4.5), dpi=100)
        fig.text(0.04, 0.92, "As tasks are added, close calls resolve at different speeds", fontsize=13.5, color=INK)
        fig.text(0.04, 0.855, f"Tasks in the benchmark: {total}", fontsize=11, color=MUTED)
        ax = fig.add_axes([0.3, 0.24, 0.38, 0.54])
        ys = np.arange(len(run))[::-1]
        for y, row in zip(ys, res["rows"]):
            ax.barh(y, 100 * row["p_switch"], color=VERDICT_COLOR[row["verdict"]], height=0.5)
            label = row["verdict"]
            if row["more_tasks"]:
                label += f"\nabout {row['more_tasks']} more tasks"
            elif row["near_break_even"]:
                label += "\nnear break-even"
            ax.text(1.04, y, label, transform=ax.get_yaxis_transform(), va="center",
                    fontsize=10, color=VERDICT_TEXT[row["verdict"]])
        for x in (10, 90):
            ax.axvline(x, color=MUTED, lw=0.9, ls=(0, (3, 3)))
        ax.set_xlim(0, 100)
        ax.set_xticks([10, 50, 90], ["10%", "50%", "90%"])
        ax.set_yticks(ys, [f"{SHORT[r['kind']]}  ({r['n']})" for r in run])
        ax.tick_params(axis="y", length=0, labelsize=10.5)
        ax.spines["left"].set_visible(False)
        ax.set_xlabel("Chance that switching to B pays")
        footer(fig, "A missed result costs 3,000 credits; a needless message counts as half. "
                    "Switch above 90%, keep below 10%.")
        frames.append(frame_image(fig))
        durations.append(420)
        plt.close(fig)
    durations[0] = 1800
    durations[-1] = 4000
    save_gif(frames, durations, "evidence")


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    rerun_noise()
    regimes_pooling()
    pricing()
    evidence()
