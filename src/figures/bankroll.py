"""Plot how often a starting bankroll in US dollars sufficed to reach a positive gain, in the reference order and the Pula style."""
import csv
from matplotlib.ticker import LogLocator, NullFormatter

MAXIMUM = {"BTC": "43304.1546171829", "BCH": "42899.5253099388"}
MARKERS = ["1", "10", "100", "1000", "10000"]
TICKS = [1,2,5,10,20,50,100,200,500,1000,2000,5000,10000,20000]
LABELS = ["1","2","5","10","20","50","100","200","500","1k","2k","5k","10k","20k"]
SHARES = range(0, 91, 10)


def shares(root, name, chain, rule):
    # Bankroll in dollars and percentage of streaks that it carried to a first profit.
    column = "bankroll_usd" if name.endswith("grid.csv") else "bankroll"
    with (root / "order-sensitivity" / name).open(newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if (r["chain"], int(r["rule"])) == (chain, rule)]
    return {row[column]: float(row["reference"]) for row in rows}


def draw_curve(ax, root, chain, rule, style):
    colour, marker = style
    curve = shares(root, "usd-bankroll-grid.csv", chain, rule)
    ax.plot([*map(float, curve)], curve.values(), color=colour, lw=1.6)
    exact = shares(root, "usd-bankroll.csv", chain, rule)
    values = MARKERS + [MAXIMUM[chain]]
    ax.plot([*map(float, values)], [exact[v] for v in values],
            ls="", marker=marker, ms=4, color=colour, clip_on=False, zorder=4)


def bankroll_axis(ax, chain):
    ax.set(xscale="log", xlim=(TICKS[0], float(MAXIMUM[chain])))
    ax.set_xticks(TICKS + [float(MAXIMUM[chain])], LABELS + [f"{float(MAXIMUM[chain])/1000:.1f}k"], rotation=45, ha="right", rotation_mode="anchor")
    ax.xaxis.set_minor_locator(LogLocator(subs=(3,4,6,7,8,9)))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.grid(axis="x", color=".88", linewidth=.55)


def share_axis(ax, chain):
    ax.set_title(chain, weight="bold", pad=5)
    ax.set(yticks=SHARES, ylim=(0, SHARES[-1]))
    ax.grid(axis="y", color=".8", linewidth=.55)


def budget_targets(root, grid, chains, marks):
    for ax, chain in zip(grid[:,0], chains):
        share_axis(ax, chain)
        bankroll_axis(ax, chain)
        for rule, style in enumerate(marks, 1):
            draw_curve(ax, root, chain, rule, style)
