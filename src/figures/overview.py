"""Plot the five paired order comparisons in the journal's Figure 14."""
import csv
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[2] / "results" / "ledger"
COLOURS = ("#387eb8", "#ff8300", "#30804a")
NAMES = ("Flat Betting", "Martingale", "D'Alembert")
LABELS = {
    "win_rate": "Wagers with\na net gain (%)",
    "profit_rate": "Streaks ending\nwith a net gain (%)",
    "whole.roi": "Aggregate return\n(USD)",
    "sufficient": "Streaks reaching a\nnet gain at least once\n(no bankroll limit)",
    "10": "Streaks reaching a\nnet gain at least once\n(starting with \\$10)",
}


def read(name):
    with (ROOT / "order-sensitivity" / name).open(encoding="utf-8") as file:
        yield from csv.DictReader(file)


def values():
    data = {(r["chain"], r["metric"], int(r["rule"])): r for r in read("ranges.csv")}
    return data | {(r["chain"], r["bankroll"], int(r["rule"])): r for r in read("usd-bankroll.csv")}


def span(ax, y, colour, row, lo, hi, alpha):
    left = float(row[lo]) - float(row["reference"])
    width = float(row[hi]) - float(row[lo])
    ax.barh(y, width, left=left, height=.18, color=colour, alpha=alpha)


def markers(ax, y, colour, row):
    x = float(row["reference"])
    ax.plot(float(row["med"])-x, y, "|", ms=8, color="k", mew=1)
    ax.plot(float(row["last_order"])-x, y, "D", ms=5, mfc=colour, mec="k", mew=.7)
    ax.plot(float(row["tx_hash"])-x, y, "^", ms=5, mfc="white", mec=colour, mew=1)


def comparison(ax, y, row, colour):
    assert int(row["defined"]) == 200
    span(ax, y, colour, row, "minimum", "maximum", .28)
    span(ax, y, colour, row, "p05", "p95", .65)
    markers(ax, y, colour, row)


def metric_rows(ax, data, chain, j, metric):
    rules = [1, 2, 3]
    for i, rule in enumerate(rules):
        y = j + (i-(len(rules)-1)/2)*.26
        comparison(ax, y, data[chain, metric, rule], COLOURS[rule-1])


def axes(ax, chain):
    ax.set(title=chain, xlim=(-3.2, 5.4), ylim=(len(LABELS)-.5, -.5))
    ax.set_xticks([-2, 0, 2, 4], ["−2", "0", "+2", "+4"])
    ax.set_yticks(range(len(LABELS)), LABELS.values())
    ax.tick_params(left=chain=="BTC", labelleft=chain=="BTC")
    ax.spines[["top", "right"]].set_visible(False)


def grid(ax):
    ax.grid(axis="x", color="#dcdcdc", lw=.6)
    for y in range(len(LABELS)-1):
        ax.axhline(y+.5, color="#e0e0e0", lw=.75)
    ax.axvline(0, color="#333333", ls="--", lw=.9, zorder=1.5)


def keys():
    return [Patch(fc=".82", label="200 random (min–max)"),
            Patch(fc=".60", label="5th–95th pct."),
            Line2D([], [], marker="|", color="k", ls="", ms=9, label="Random median"),
            Line2D([], [], marker="D", color=".35", mec="k", ls="", ms=5, label="Last"),
            Line2D([], [], marker="^", color=".25", mfc="white", ls="", ms=5, label="Tx hash"),
            Line2D([], [], color=".2", ls="--", lw=.9, label="Reference order")]


def footer(fig):
    style = dict(loc="lower center", ncols=3, handlelength=1, columnspacing=1, handletextpad=.45)
    fig.text(.645, .225, "Difference from reference order (percentage points)", ha="center")
    patches = [Patch(fc=c, label=n) for c,n in zip(COLOURS,NAMES)]
    fig.legend(handles=patches, frameon=False, bbox_to_anchor=(.5,.124), **style)
    fig.legend(handles=keys(), frameon=True, bbox_to_anchor=(.5,.002), **style)


def panel(ax, chain, data):
    axes(ax,chain)
    grid(ax)
    for j,metric in enumerate(LABELS):
        metric_rows(ax,data,chain,j,metric)


def overview():
    fig, pair = plt.subplots(1,2,figsize=(464/72,358/72))
    fig.subplots_adjust(left=.305, right=.985, bottom=.321, top=.928, wspace=.10)
    data = values()
    for ax,chain in zip(pair, ("BTC","BCH")):
        panel(ax,chain,data)
    finish(fig)


def finish(fig):
    footer(fig)
    path = ROOT.parents[1] / "work/figures/pula/sensitivity/overview.pdf"
    fig.savefig(path, metadata={"CreationDate":None},dpi=300)
    plt.close(fig)
