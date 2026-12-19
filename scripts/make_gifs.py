"""Generate static figures, optional animations, and a link preview."""

import argparse

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

from matplotlib import font_manager
from PIL import Image

from didymus.core import (
    DEFAULT_MISS,
    DEFAULT_MESSAGE,
    fit,
    price,
    directional_mean,
    expected_value,
)

from didymus.scenario import (
    ROUTINES,
    GAPS,
    benchmark,
)

from scripts import ROOT, ASSETS


INK = "#202C33"
MUTED = "#53636C"
RULE = "#CDD6DB"
BLUE = "#245D7C"
GREEN = "#21624F"
GOLD = "#A46A27"
PAPER = "#FFFFFF"
TINT = "#E4EDF2"


font_path = ROOT / "scripts" / "Literata.ttf"

if font_path.exists():
    font_manager.fontManager.addfont(str(font_path))

    font_name = font_manager.FontProperties(
        fname=str(font_path)
    ).get_name()
else:
    font_name = "DejaVu Serif"


plt.rcParams.update({
    "font.family": font_name,
    "font.size": 11,
    "figure.facecolor": PAPER,
    "axes.facecolor": PAPER,
    "axes.edgecolor": RULE,
    "axes.labelcolor": MUTED,
    "text.color": INK,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "text.parse_math": False,
})


def canvas(title, subtitle, note, left=0.13):
    fig = plt.figure(figsize=(10, 5.5), dpi=100)

    fig.text(
        0.045, 0.92,
        title,
        fontsize=16,
        color=INK,
    )

    fig.text(
        0.045, 0.855,
        subtitle,
        fontsize=11,
        color=MUTED,
    )

    ax = fig.add_axes([
        left,
        0.215,
        0.95 - left,
        0.54,
    ])

    fig.text(
        0.045, 0.045,
        note,
        fontsize=10,
        color=MUTED,
    )

    return fig, ax


def frame(fig):
    fig.canvas.draw()

    image = Image.fromarray(
        np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy()
    )

    plt.close(fig)

    return image


def save(name, images, animated=True, delay=500):
    ASSETS.mkdir(parents=True, exist_ok=True)

    images = list(images)

    if not images:
        raise ValueError(f"No frames generated for {name}.")

    still_path = ASSETS / f"{name}.png"

    images[-1].save(
        still_path,
        optimize=True,
    )

    print(
        f"{still_path.name}: "
        f"{still_path.stat().st_size / 1024:.0f} KB"
    )

    if not animated or len(images) == 1:
        return

    palette = images[-1].quantize(
        colors=128,
        method=Image.Quantize.MEDIANCUT,
        dither=Image.Dither.NONE,
    )

    frames = [
        image.quantize(
            palette=palette,
            dither=Image.Dither.NONE,
        )
        for image in images
    ]

    durations = [delay] * len(frames)
    durations[0] = max(delay, 1100)
    durations[-1] = 3000

    path = ASSETS / f"{name}.gif"

    frames[0].save(
        path,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=1,
        optimize=True,
        disposal=1,
    )

    print(
        f"{path.name}: "
        f"{len(frames)} frames, "
        f"{path.stat().st_size / 1024:.0f} KB"
    )


def rerun_noise(animated=True):
    """Independent samples, not repeated executions of fixed tasks."""

    rng = np.random.default_rng(747)

    # Both models have a true pass probability of 0.76.
    # Conditional dependence is represented by the paired table.
    probabilities = [0.67, 0.09, 0.09, 0.15]

    samples = rng.multinomial(
        50, probabilities, size=30
    )

    # Cell order: PP, P-miss, miss-P, miss-miss
    gaps = samples[:, 2] - samples[:, 1]

    limit = max(5, int(np.max(np.abs(gaps))) + 1)

    def frames():
        steps = range(1, 31) if animated else [30]

        for end in steps:
            fig, ax = canvas(
                "How much can a benchmark score vary?",
                "The population pass rate is 76% for both models.",
                "Each point is an independent sample of 50 paired tasks.",
            )

            xs = np.arange(1, end + 1)
            ys = gaps[:end]

            colors = [
                GREEN if y > 0 else BLUE if y < 0 else MUTED
                for y in ys
            ]

            ax.axhline(0, color=RULE, linewidth=1.3)

            ax.vlines(
                xs, 0, ys,
                color=RULE,
                linewidth=1.1,
            )

            ax.scatter(
                xs, ys,
                c=colors,
                s=47,
                zorder=3,
            )

            ax.set_xlim(0, 31)
            ax.set_ylim(-limit, limit)

            ax.set_xticks([1, 5, 10, 15, 20, 25, 30])
            ax.set_xlabel("Benchmark sample")
            ax.set_ylabel("Additional passes by B")

            yield frame(fig)

    save(
        "rerun_noise",
        frames(),
        animated=animated,
        delay=420,
    )


def regimes_pooling(animated=True):
    """Independent intervals and alternative pooled posterior means."""

    tables = benchmark()

    independent = [
        price(fit(t, gap))
        for t, gap in zip(tables, GAPS)
    ]

    pooled = 100 * expected_value(
        directional_mean(tables), GAPS
    )

    means = 100 * np.array([
        r.mean for r in independent
    ])

    low = 100 * np.array([
        r.low for r in independent
    ])

    high = 100 * np.array([
        r.high for r in independent
    ])

    y = np.arange(len(ROUTINES))[::-1]

    xmin = min(0, float(low.min()), float(pooled.min()))
    xmax = max(0, float(high.max()), float(pooled.max()))

    padding = 0.09 * max(1, xmax - xmin)

    def frames():
        steps = range(len(ROUTINES) + 1) if animated else [len(ROUTINES)]

        for end in steps:
            fig, ax = canvas(
                "How much does pooling change the estimate?",
                "Circles: independent model. Squares: directional pooling.",
                "Lines show 80% credible intervals for the independent model.",
                left=0.245,
            )

            ax.axvline(
                0, color=MUTED, linewidth=1, linestyle="--"
            )

            for k, row_y in enumerate(y):
                ax.plot(
                    [low[k], high[k]],
                    [row_y, row_y],
                    color=BLUE,
                    linewidth=2,
                )

                ax.scatter(
                    means[k],
                    row_y,
                    color=BLUE,
                    s=58,
                    zorder=4,
                )

                if k < end:
                    ax.scatter(
                        pooled[k],
                        row_y - 0.18,
                        color=GOLD,
                        marker="s",
                        s=55,
                        zorder=4,
                    )

            ax.set_yticks(
                y,
                [
                    f"{r.name} ({int(t.sum())})"
                    for r, t in zip(ROUTINES, tables)
                ],
            )

            ax.set_xlim(xmin - padding, xmax + padding)
            ax.set_ylim(-0.6, len(ROUTINES) - 0.35)

            ax.tick_params(axis="y", length=0)
            ax.spines["left"].set_visible(False)

            ax.set_xlabel(
                "Expected net saving from B per 100 tasks ($)"
            )

            yield frame(fig)

    save(
        "regimes_pooling",
        frames(),
        animated=animated,
        delay=900,
    )


def pricing(animated=True):
    """Sensitivity of the account-brief decision to the cost of a miss."""

    t = benchmark()[0]
    model = fit(t, GAPS[0])

    prices = np.linspace(0, 6, 121)

    results = [
        price(model, float(m), DEFAULT_MESSAGE)
        for m in prices
    ]

    mean = 100 * np.array([r.mean for r in results])
    low = 100 * np.array([r.low for r in results])
    high = 100 * np.array([r.high for r in results])

    def frames():
        steps = range(0, len(prices), 5) if animated else [len(prices)-1]

        for index in steps:
            current = prices[index]

            fig, ax = canvas(
                "What is a missed result worth?",
                f"Account brief. The assumed cost of a miss is ${current:.2f}.",
                "The mean saving crosses zero at $1.80. The shaded area is an 80% credible interval.",
            )

            ax.fill_between(
                prices,
                low,
                high,
                color=TINT,
                linewidth=0,
            )

            ax.plot(
                prices,
                mean,
                color=BLUE,
                linewidth=2.2,
            )

            ax.axhline(0, color=MUTED, linewidth=1)

            ax.axvline(
                1.8,
                color=GOLD,
                linestyle="--",
                linewidth=1.2,
            )

            ax.axvline(
                current,
                color=INK,
                linewidth=1,
                linestyle=":",
            )

            ax.scatter(
                current,
                mean[index],
                color=INK,
                s=60,
                zorder=5,
            )

            ax.set_xlim(0, 6.1)

            bottom = min(float(low.min()), 0)
            top = max(float(high.max()), 0)

            padding = (top - bottom) * 0.1

            ax.set_ylim(bottom - padding, top + padding)

            ax.set_xlabel("Cost of one missed result ($)")
            ax.set_ylabel("Net savings per 100 tasks ($)")

            yield frame(fig)

    save(
        "pricing",
        frames(),
        animated=animated,
        delay=260,
    )


def evidence(animated=True):
    """Nested samples. More observations can change either direction."""

    y = np.arange(len(ROUTINES))[::-1]

    def frames():
        steps = range(1, 7) if animated else [6]

        for scale in steps:
            tables = benchmark(sample=1, scale=scale)

            results = [
                price(fit(t, gap))
                for t, gap in zip(tables, GAPS)
            ]

            fig, ax = canvas(
                "What changes when we add more tasks?",
                f"{int(tables.sum())} paired observations.",
                "Earlier observations are retained. The vertical lines mark 10% and 90%.",
                left=0.245,
            )

            for x in (10, 90):
                ax.axvline(
                    x,
                    color=MUTED,
                    linewidth=1,
                    linestyle="--",
                )

            for row_y, result in zip(y, results):
                probability = 100 * result.probability

                color = (
                    GREEN if result.action == "Switch to B"
                    else BLUE if result.action == "Keep A"
                    else GOLD
                )

                ax.barh(
                    row_y,
                    probability,
                    color=color,
                    height=0.47,
                )

                ax.text(
                    103,
                    row_y,
                    f"{probability:.1f}%",
                    va="center",
                    color=INK,
                    fontsize=10,
                )

            ax.set_xlim(0, 120)
            ax.set_xticks([0, 10, 25, 50, 75, 90, 100])

            ax.set_yticks(
                y,
                [
                    f"{r.name} ({int(t.sum())})"
                    for r, t in zip(ROUTINES, tables)
                ],
            )

            ax.set_ylim(-0.6, len(ROUTINES) - 0.35)

            ax.spines["left"].set_visible(False)
            ax.tick_params(axis="y", length=0)

            ax.set_xlabel(
                "Posterior probability that B costs less (%)"
            )

            yield frame(fig)

    save(
        "evidence",
        frames(),
        animated=animated,
        delay=950,
    )


def preview():
    fig = plt.figure(figsize=(12, 6.3), dpi=100)

    fig.text(
        0.065,
        0.84,
        "Didymus",
        fontsize=35,
        color=INK,
    )

    fig.text(
        0.065,
        0.745,
        "When is the more expensive model worth paying for?",
        fontsize=18,
        color=MUTED,
    )

    model = fit(benchmark()[0], GAPS[0])

    xs = np.linspace(0, 6, 80)

    results = [
        price(model, float(m), DEFAULT_MESSAGE)
        for m in xs
    ]

    ys = np.array([100*r.mean for r in results])

    low = np.array([100*r.low for r in results])
    high = np.array([100*r.high for r in results])

    ax = fig.add_axes([0.13, 0.16, 0.79, 0.46])

    ax.fill_between(xs, low, high, color=TINT)

    ax.plot(
        xs, ys,
        linewidth=3,
        color=BLUE,
    )

    ax.axhline(0, color=MUTED)

    ax.scatter(
        [1.8], [0],
        color=GOLD,
        s=90,
        zorder=5,
    )

    ax.annotate(
        "Break-even: $1.80",
        xy=(1.8, 0),
        xytext=(2.35, 35),
        arrowprops={
            "arrowstyle": "-",
            "color": GOLD,
        },
        fontsize=13,
    )

    ax.set_xlabel("Cost of a missed result ($)")
    ax.set_ylabel("Savings per 100 tasks ($)")

    fig.savefig(
        ASSETS / "preview.png",
        facecolor=PAPER,
    )

    plt.close(fig)

    print("preview.png generated.")


def build(animated=True):
    ASSETS.mkdir(parents=True, exist_ok=True)

    rerun_noise(animated)
    regimes_pooling(animated)
    pricing(animated)
    evidence(animated)
    preview()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--stills-only",
        action="store_true",
    )

    args = parser.parse_args()

    build(animated=not args.stills_only)
