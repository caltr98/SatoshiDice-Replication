"""Render funding and payout shares with their feasible allocation bounds."""

import csv
from itertools import accumulate
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, PathPatch
from matplotlib.path import Path as PlotPath
import numpy as np


HERE = Path(__file__).resolve().parents[2]
CHAINS = {"BTC": "Bitcoin", "BCH": "Bitcoin Cash"}
SATOSHIS = 100_000_000
CATEGORY_COLORS = {
    "Earlier SatoshiDice payouts": "#147d64",
    "Coinbase reward": "#87521f",
    "Exchange": "#1464b4",
    "Exchange + Miner / mining pool": "#783c99",
    "Exchange + Miner / mining pool + Service": "#4c45a6",
    "Gambling": "#be3442",
    "Market": "#b24e83",
    "Miner / mining pool": "#d35d05",
    "Miner / mining pool + Service": "#9a7600",
    "Mixing service": "#4f4140",
    "Service": "#26879e",
    "Service + Wallet service": "#657c17",
    "Wallet service": "#405533",
    "Organization": "#63739f",
    "Software project": "#a16c8c",
    "Other labelled category": "#585163",
    "Named service, no type": "#778499",
    "Unidentified or unresolved": "#626a76",
    "SatoshiDice": "#14545c",
    "Same cluster": "#859e35",
    "Unidentified payout recipient": "#a19f98",
}
FIGURE_LABELS = {
    "Earlier SatoshiDice payouts": "SatoshiDice payout",
    "Unidentified or unresolved": "Unknown or unresolved",
    "Mixed internal and external": "Mixed destinations",
    "Destination unresolved": "Unresolved spend",
    "Exchange + Miner / mining pool": "Exchange + miner",
    "Miner / mining pool + Service": "Miner + service",
    "Service + Wallet service": "Service + Wallet\nservice",
    "Exchange + Miner / mining pool + Service": "Exchange + miner + service",
    "Unidentified payout recipient": "Unknown recipient",
}


def shares(rows):
    total = sum(value for _, value, _ in rows)
    return [value / total for _, value, _ in rows]


def percentage(value, digits=2):
    if digits == 2 and 0 < value < .01:
        return "<0.01%"
    return f"{value:.{digits}f}%"


def distinct_precision(values):
    digits = 3
    while len({percentage(v, digits) for v in values}) < len(set(values)):
        digits += 1
    return digits


def share_labels(low, estimate, high):
    values = low, estimate, high
    hidden = low != high and percentage(low) == percentage(high)
    digits = distinct_precision(values) if hidden else 2
    return tuple(percentage(v, digits) for v in values)


def draw_share(ax, right, y, labels):
    low, estimate, high = labels
    ax.text(right, y + 5, estimate, fontsize=9, va="center", ha="right", color="#18283c", fontweight="bold")
    ax.text(right, y - 5, f"[{low}, {high}]", fontsize=8.5, va="center", ha="right", color="#435a70")


def draw_category(ax, x, y, name):
    label = FIGURE_LABELS.get(name, name)
    ax.text(x, y if "\n" in label else y + 5, label, fontsize=9, va="center", linespacing=1, color="#18283c")


def tick_labels(ax, x, ys, rows, fraction, side, bounds):
    right = 156 if side == "funding" else 449
    for y, (name, _, _), share in zip(ys, rows, fraction, strict=True):
        draw_category(ax, x, y, name)
        low, high = bounds[side, name]
        draw_share(ax, right, y, share_labels(low, 100 * share, high))


def ribbon(ax, x0, x1, source, target, color):
    a, b = source
    c, d = target
    m = (x0 + x1) / 2
    vertices = [(x0, a), (m, a), (m, c), (x1, c), (x1, d),
                (m, d), (m, b), (x0, b), (x0, a)]
    codes = [PlotPath.MOVETO, *[PlotPath.CURVE4] * 3, PlotPath.LINETO,
             *[PlotPath.CURVE4] * 3, PlotPath.CLOSEPOLY]
    ax.add_patch(PathPatch(PlotPath(vertices, codes), facecolor=color, edgecolor="none", alpha=.86))


def intervals(heights, top, gap):
    starts = top - np.array([0, *accumulate(heights[:-1] + gap)])
    return list(zip(starts, starts - heights, strict=True))


def label_intervals(heights, ys):
    label_spacing = ys[0] - ys[1]
    half_widths = np.minimum(heights, label_spacing - 3) / 2
    return list(zip(ys + half_widths, ys - half_widths, strict=True))


def connect_ribbons(ax, rows, fraction, ys, side):
    x0, x1 = (161, 191) if side == "funding" else (256, 293)
    minimum_width = 4  # Match the size of the original label swatches.
    heights = minimum_width + (98 - minimum_width * len(rows)) * np.array(fraction)
    outer = label_intervals(heights, ys)
    inner = intervals(heights, ax.get_ylim()[1] / 2 + 55, 1)
    for (_, _, color), outside, inside in zip(rows, outer, inner, strict=True):
        ribbon(ax, x0, x1, *((outside, inside) if side == "funding" else (inside, outside)), color)


def center_box(ax, chain, stakes, payouts):
    offset = (ax.get_ylim()[1] - 123) / 2
    box = FancyBboxPatch((191, 8 + offset), 65, 110, boxstyle="round,pad=2,rounding_size=5",
                         facecolor="#f3f6f9", edgecolor="#60758a", linewidth=.7)
    ax.add_patch(box)
    ax.text(223.5, 95 + offset, CHAINS[chain], ha="center", va="center", fontsize=8.8, fontweight="bold")
    ax.text(223.5, 65 + offset, f"{stakes:,.2f}\n{chain} wagered", ha="center", va="center", fontsize=8.5)
    ax.text(223.5, 37 + offset, f"{payouts:,.2f}\n{chain} after fees", ha="center", va="center", fontsize=8.5)


def panel(ax, height, chain, stakes, payouts, bounds):
    ax.set(xlim=(0, 454), ylim=(0, height), aspect="equal")
    ax.axis("off")
    draw_side(ax, "funding", 4, stakes, bounds)
    draw_side(ax, "destinations", 297, payouts, bounds)
    center_box(ax, chain, sum(v for _, v, _ in stakes) / SATOSHIS, sum(v for _, v, _ in payouts) / SATOSHIS)


def draw_side(ax, side, x, rows, bounds):
    ys = np.linspace(ax.get_ylim()[1] - 17, 15, len(rows))
    fraction = shares(rows)
    tick_labels(ax, x, ys, rows, fraction, side, bounds)
    connect_ribbons(ax, rows, fraction, ys, side)


def print_size(fig):
    scale = 12 / min(t.get_fontsize() for ax in fig.axes for t in ax.texts)
    fig.set_size_inches(fig.get_size_inches() * scale)
    for text in [*fig.texts, *(t for ax in fig.axes for t in ax.texts)]:
        text.set_fontsize(text.get_fontsize() * scale)


def headings(fig, total_height):
    for (x, label), subtitle in zip(((4, "Funding sources"), (191, "SatoshiDice"), (297, "Payout destinations")),
                                    ("Share of known stakes", "", "Share of spent payouts after fees"), strict=True):
        fig.text(x / 454, 1 - 11 / total_height, label, fontsize=11, fontweight="bold", color="#18283c")
        fig.text(x / 454, 1 - 26 / total_height, subtitle, fontsize=9, color="#435a70")


def draw_flows(fig, flows, bounds, heights, total_height):
    headings(fig, total_height)
    for chain, (stakes, payouts) in flows.items():
        bottom = 9 if chain == "BCH" else 18 + heights["BCH"]
        ax = fig.add_axes([0, bottom / total_height, 1, heights[chain] / total_height])
        panel(ax, heights[chain], chain, stakes, payouts, bounds[chain])


def render(figure, flows, bounds):
    heights = {chain: 32 + 23 * (max(map(len, sides)) - 1) for chain, sides in flows.items()}
    total_height = sum(heights.values()) + 47
    fig = plt.figure(figsize=(454 / 72, total_height / 72))
    draw_flows(fig, flows, bounds, heights, total_height)
    save_figure(fig, figure)


def save_figure(fig, figure):
    print_size(fig)
    fig.savefig(figure, metadata={"CreationDate": None})
    plt.close(fig)



def categories(rows, chain, side):
    return [(r["category"], float(r["sats"]), CATEGORY_COLORS[r["category"]])
            for r in rows if r["chain"] == chain and r["side"] == side and float(r["sats"]) > 0]


def read_rows(path):
    with path.open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def plot_bounds(path):
    bounds = {chain: {} for chain in CHAINS}
    for row in read_rows(path):
        bounds[row["chain"]][row["side"], row["category"]] = float(row["min_pct"]), float(row["max_pct"])
    return bounds


def plot_data(path):
    rows = read_rows(path)
    return {chain: (categories(rows, chain, "funding"), categories(rows, chain, "destinations"))
            for chain in CHAINS}


if __name__ == "__main__":
    plt.rcParams["pdf.fonttype"] = 42
    data = HERE / "results" / "flows"
    output = HERE / "work" / "figures"
    output.mkdir(exist_ok=True,parents=True)
    render(output / "wager-flows.pdf", plot_data(data / "wager-flows.csv"),
           plot_bounds(data / "wager-flows-bounds.csv"))
