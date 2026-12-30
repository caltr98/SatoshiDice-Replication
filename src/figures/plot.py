"""Render the journal figures from the verified wager tables. Run from the archive root."""
import csv
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from bankroll import budget_targets
from overview import overview
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np

ROOT = Path(__file__).resolve().parents[2] / "results" / "ledger"
OUT = ROOT.parents[1] / "work" / "figures" / "pula"
CHAINS = ("BTC", "BCH")
RULES = ("Flat Betting", "Martingale", "D'Alembert")
BLUE, ORANGE = "#387eb8", "#ff8300"
BARS, BROWN = "#0773ad", "#b56120"
MARKS = ((BLUE, "o"), (ORANGE, "s"), ("#30804a", "^"))
LENGTHS = [*range(2, 11), 15, 20, 30, 50, 100, 150, 200, 201]
LENGTH_NAMES = [*range(2, 11), "11-15", "16-20", "21-30", "31-50", "51-100", "101-150", "151-200", ">200"]
GROUPS = [10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 10001]
EDGES = ["0", ".001", ".005", ".01", ".05", ".1", ".5", "1+"]
mpl.rcParams.update({"font.family":"DejaVu Sans", "font.size":12, "axes.titlesize":12,
    "axes.labelsize":12, "axes.linewidth":.75, "legend.fontsize":12, "legend.framealpha":1,
    "xtick.labelsize":12, "ytick.labelsize":12, "axes.axisbelow":True, "pdf.fonttype":42,
    "xtick.major.pad":2, "ytick.major.pad":2, "xtick.major.size":3, "ytick.major.size":3})

def read(file):
    with (ROOT / file).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))

RANGES = read("draw/ranges.csv")

def rows(chain, rule, table):
    data = read(f"tables/{chain}0/{table}.csv")
    return [r for r in data if int(r["rule"]) == rule]

def lookup(chain, rule, table, kind=None):
    data = rows(chain, rule, table)
    return {int(r["k"]):r for r in data if r.get("kind") == kind}

def total(chain, rule, field="streaks"):
    return int(rows(chain, rule, "quality")[0][field])

def figure(height, shape, margins, gap):
    fig, grid = plt.subplots(*shape, figsize=(464/72, height/72), squeeze=False)
    left, right, bottom, top = margins
    fig.subplots_adjust(left/464, bottom/height, 1-right/464, 1-top/height, *gap)
    return fig, grid

def save(fig, name):
    path = OUT / (name + ".pdf")
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, metadata={"CreationDate":None}, dpi=300)
    plt.close(fig)

def legend(fig, handles, y=.01):
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(.5,y), borderaxespad=0,
               ncol=len(handles), columnspacing=1.1, handlelength=1.6, handletextpad=.45,
               edgecolor=".35", fancybox=True, borderpad=.28)

def axis(ax, ticks, labels, top):
    ax.set_yticks(ticks, labels)
    ax.set_ylim(0, top)
    ax.grid(axis="y", color=".8", linewidth=.55)

def rule_title(ax, chain, rule):
    ax.set_title(f"{chain}   {RULES[rule-1]}", weight="bold", pad=4)

def panels(grid):
    for rule, pair in enumerate(grid, 1):
        for chain, ax in zip(CHAINS, pair):
            rule_title(ax, chain, rule)
            yield ax, chain, rule

def lower_labels(ax, show, labels, rotation=0):
    ax.set_xticks(range(len(labels)), labels, rotation=rotation)
    ax.tick_params(axis="x", labelbottom=show, length=2 if show else 0)
    ax.set_xlim(-.55, len(labels)-.45)

def bar_ticks(ax, chain):
    ax.tick_params(labelleft=chain=="BTC", length=0)
    axis(ax, np.log10([1, 11, 1001, 100001]), ["0","10","1k","100k"], 10.75)
    ax.spines[["top","right","left"]].set_visible(False)

def length_bars(ax, n):
    y = np.log10(n+1)
    ax.bar(range(len(n)), y, width=.77, color=BARS)
    for k, count in enumerate(n):
        ax.text(k, y[k]+.2, str(count), rotation=90, ha="center", va="bottom",
                bbox=dict(facecolor="white",edgecolor="none",pad=0))

def lengths():
    fig, grid = plt.subplots(3, 2, figsize=(580/72, 636/72))
    fig.subplots_adjust(48/580, 80/636, 1-9/580, 1-22/636, .1, .77)
    for ax, chain, rule in panels(grid):
        length_panel(ax, chain, rule)
    fig.text(.506,.008,"Streak length (wagers)", ha="center", weight="bold")
    save(fig, "lengths")

def length_counts(data):
    return np.array([int(data.get(k, {}).get("n", 0)) for k in LENGTHS])

def length_panel(ax, chain, rule):
    n = length_counts(lookup(chain, rule, "length"))
    assert n.sum() == total(chain, rule)
    bar_ticks(ax, chain)
    length_bars(ax, n)
    length_labels(ax, chain, rule)

def length_labels(ax, chain, rule):
    lower_labels(ax, True, LENGTH_NAMES, 90)
    ax.tick_params(axis="x", labelsize=12)
    ax.set_title(f"{chain} {RULES[rule-1]}", weight="bold", pad=5)

def share(n, total_n):
    pct = 100*n/total_n
    return "<1" if 0 < pct < 1 else f"{pct:.0f}"

def stake_axes(ax, chain):
    axis(ax, np.log10([1,101,10001,1000001]), ["0","100","10k","1M"], 8.15)
    ax.tick_params(axis="y", labelleft=chain=="BTC", colors=BLUE)
    right = ax.twinx()
    right.set_yscale("log")
    return configure_dollars(right, chain)

def configure_dollars(ax, chain):
    ax.set_ylim(.008, 65000)
    ax.set_yticks([.01,1,100,10000], [".01","1","100","10k"])
    ax.minorticks_off()
    ax.tick_params(axis="y", labelright=chain=="BCH", colors="#c15d00")
    return ax

def stake_bars(ax, n):
    ax.bar(range(8), np.log10(n+1), color="#78a6cc", width=.76)
    for k, count in enumerate(n):
        ax.text(k,7.99,share(count,n.sum()),ha="center",va="top")

def stake_panel(ax, chain, rule, kind):
    data = lookup(chain, rule, "stakes", kind)
    n = np.array([int(data.get(k,{}).get("n",0)) for k in range(8)])
    assert n.sum() == total(chain, rule, "streaks" if kind=="opening" else "bets")
    stake_bars(ax, n)
    stake_axes(ax, chain).plot(range(8), [float(data.get(k,{}).get("usd",np.nan)) for k in range(8)], "o-", color=ORANGE, ms=4)

def stakes(kind):
    fig, grid = figure(350, (3,2), (38,34,78,18), (.1,.41))
    for ax, chain, rule in panels(grid):
        stake_panel(ax, chain, rule, kind)
        lower_labels(ax, rule==3, EDGES, 55)
    stake_footer(fig, kind)

def stake_footer(fig, kind):
    fig.text(.5,.099,"Stake in BTC or BCH (lower limit)", ha="center")
    legend(fig, [Patch(color="#78a6cc", label="Wagers (left), shares in %"),
                 Line2D([],[],color=ORANGE,marker="o",ms=5,label="Mean USD (right)")])
    save(fig, "opening" if kind=="opening" else "stakes")

def strategy_keys():
    return [Line2D([], [], color=c, marker=m, ms=5, label=name)
            for name,(c,m) in zip(RULES, MARKS)]

def series(chain, rule, metric, keys):
    records = {int(r["bin"]):r for r in RANGES if r["chain"]==chain and
               int(r["rule"])==rule and r["metric"]==metric}
    assert all(int(records[k]["defined"]) == 3 for k in keys)
    return np.array([[float(records[k][col]) for k in keys] for col in ("reference","minimum","maximum")])

def trace(ax, x, values, rule, band):
    c, marker = MARKS[rule-1]
    y, low, high = values
    if band:
        ax.fill_between(x, low, high, color=c, alpha=.26, edgecolor=c, linewidth=.55)
    ax.plot(x,y,marker=marker,color=c,ms=3.9,lw=1.25)

def minimum_axis(ax, top):
    ax.grid(axis="x", color=".84", lw=.5)
    ax.set_xticks([2,4,6,8,10,12,15])
    ax.set_xlim(1.65,15.35)
    ax.tick_params(labelbottom=not top)

def profit_panel(ax, chain, band):
    ax.set_title(chain, weight="bold", pad=4)
    axis(ax, [0,25,50,75,100], ["0","25","50","75","100"], 103)
    minimum_axis(ax, not band)
    for r in range(1,4):
        trace(ax,range(2,16),series(chain,r,"minimum..rate",range(2,16)),r,band)

def count_panel(ax, chain):
    axis(ax,[1,3,5],["10","1k","100k"],6.2)
    minimum_axis(ax, False)
    for r in range(1,4):
        trace(ax,range(2,16),np.log10(series(chain,r,"minimum..n",range(2,16))),r,False)

def band_panel(ax, chain):
    axis(ax,[0,2,4,6],["0","100","10k","1M"],6.12)
    ax.set_xticks([0,4,8,11,13,16], ["2","6","10","30","100",">200"])
    ax.set_xlim(-.4,16.85)
    band_lines(ax,chain)

def band_lines(ax,chain):
    ax.set_ylim(-.19,6.12)
    for r in range(1,4):
        trace(ax,range(17),np.log10(1+series(chain,r,"length..n",LENGTHS)),r,True)

def curves(band):
    fig, grid = figure(320 if band else 280,(2,2),(56,12,68,22),(.26,.64 if band else .16))
    for col,chain in enumerate(CHAINS):
        profit_panel(grid[0,col],chain,band)
        (band_panel if band else count_panel)(grid[1,col],chain)
    curve_labels(fig, grid, band)

def curve_labels(fig, grid, band):
    grid[0,0].set_ylabel("Profitable (%)")
    grid[1,0].set_ylabel("Streaks")
    curve_x(fig, band)
    legend(fig, strategy_keys())
    save(fig,"sensitivity/lengths" if band else "minimum")

def curve_x(fig, band):
    if band:
        fig.text(.54,.536,"Minimum length (wagers)",ha="center")
    label = "Length bin (upper limit in wagers)" if band else "Minimum streak length (wagers)"
    fig.text(.54,.125 if not band else .115,label,ha="center")

def signed(x, unit):
    return np.sign(x)*np.log10(1+np.abs(x)/unit)

def quantiles(data, currency):
    raw = [[float(data.get(k,{}).get(currency+"_q"+str(q),np.nan)) for k in GROUPS] for q in (1,2,3)]
    return signed(np.array(raw),.001 if currency=="coin" else 1)

def result_line(ax, q, colour, marker, offset):
    lower,med,upper = q
    x = np.arange(len(med)) + offset
    ax.errorbar(x,med,yerr=[med-lower,upper-med],fmt=marker+"-",color=colour,ms=5,lw=1.2,
                ecolor="black" if marker=="o" else colour, elinewidth=1, capsize=2.5)

def coin_axis(ax, chain):
    ax.set_ylim(-6.65,5.65)
    ax.set_yticks(signed(np.array([-1000,-10,-.1,0,.1,10]),.001),["−1k","−10","−.1","0",".1","10"])
    ax.tick_params(axis="y", colors=BLUE)
    ax.set_ylabel("Net "+chain,color=BLUE)
    ax.grid(axis="y",color=".80",lw=.6)

def usd_axis(ax):
    ax.set_ylim(-5.32,4.52)
    ax.set_yticks(signed(np.array([-10000,-100,0,100,10000]),1),["−10k","−100","0","100","10k"])
    ax.tick_params(axis="y", colors="#c15d00")
    ax.set_ylabel("Net USD",color="#c15d00")

def count_strip(ax, data):
    for i,k in enumerate(GROUPS):
        n = int(data.get(k,{}).get("n","0"))
        ax.text(i,1.035,f"{n:,}",ha="center",va="bottom",rotation=52, transform=ax.get_xaxis_transform())

def activity_panel(ax, chain, rule):
    data = lookup(chain, rule, "activity")
    assert sum(int(row["n"]) for row in data.values()) == total(chain,rule,"players")
    count_strip(ax,data)
    paired_lines(ax,chain,data)
    ax.set_title(f"{chain} {RULES[rule-1]} (Players per group)",weight="bold",pad=54)

def paired_lines(ax,chain,data):
    right = ax.twinx()
    coin_axis(ax,chain)
    usd_axis(right)
    ax.axhline(0,color="#e96d65",ls="--",lw=.85)
    plot_pair(ax,right,data)

def plot_pair(ax,right,data):
    result_line(ax,quantiles(data,"coin"),BLUE,"o",-.08)
    result_line(right,quantiles(data,"usd"),ORANGE,"s",.08)

def activity(rule, file):
    fig, grid = figure(420,(2,1),(57,64,73,71),(.1,.86))
    for chain,ax in zip(CHAINS,grid[:,0]):
        activity_panel(ax,chain,rule)
        lower_labels(ax,chain=="BCH",["10","25","50","100","250","500","1k","2.5k","5k","10k",">10k"],48)
    activity_footer(fig,file)

def activity_footer(fig,file):
    fig.text(.5,.083,"Wagers per player (upper limit)",ha="center",weight="bold")
    legend(fig,[Line2D([],[],color=BLUE,marker="o",label="Median in coins"),
                Line2D([],[],color=ORANGE,marker="s",label="Median in USD")])
    save(fig,"activity-"+file)

def box_row(chain, rule, side):
    row = next(r for r in rows(chain,rule,"boxes-usd") if int(r["side"])==side)
    return {k:float(v) for k,v in row.items()}

def box_stats(b):
    return dict(med=b["q2"], q1=b["q1"], q3=b["q3"], mean=b["mean"],
                whislo=b["lo"], whishi=b["hi"], fliers=[b["smallest"], b["largest"]])

def boxplot(ax, data, fill):
    ax.bxp([box_stats(d) for d in data],patch_artist=True,showmeans=True,widths=.62,
           boxprops={"facecolor":fill},medianprops={"color":"black","lw":1.2},
           meanprops=dict(marker="D",mfc="#ed9ec4",mec="black",ms=5),
           flierprops=dict(marker="o",mfc="none",mec="black",ms=4))

def box_axis(ax, chain, side):
    ax.set_yscale("log")
    ax.set_ylim(1e-8,1e8)
    ax.set_yticks([1e-6,1e-3,1,1e3,1e6],["1e−6",".001","1","1k","1M"])
    ax.grid(axis="y",color=".75",lw=.6)
    ax.set_title(chain+("   Profitable streaks" if side==1 else "   Losing streaks"),weight="bold")

def box_panel(ax, chain, side):
    data = [box_row(chain,r,side) for r in range(1,4)]
    boxplot(ax,data,BARS if side==1 else BROWN)
    box_axis(ax,chain,side)
    ax.set_xticks([1,2,3],["Flat","Mart.","D’Alem."])
    annotate_boxes(ax,data)

def annotate_boxes(ax,data):
    for i,b in enumerate(data,1):
        ax.text(i, .99, f"{int(b['n']):,}", transform=ax.get_xaxis_transform(),ha="center",va="top")

def boxes():
    fig, grid = figure(400,(2,2),(61,6,56,25),(.11,.42))
    for chain, pair in zip(CHAINS,grid):
        box_panel(pair[0],chain,1)
        box_panel(pair[1],chain,-1)
    box_footer(fig,grid)

def box_footer(fig, grid):
    for left,right in grid:
        left.set_ylabel("US dollars")
        right.tick_params(labelleft=False)
    box_key(fig)
    save(fig,"boxes")

def box_key(fig):
    legend(fig,[Line2D([],[],color="black",label="Median"),
                Line2D([],[],ls="",marker="D",mfc="#ed9ec4",mec="k",label="Mean"),
                Line2D([],[],ls="",marker="o",mfc="none",mec="k",label="Extremes")])

def budget(one_stake=False):
    panel_height = 200 - 61 - 20
    gap = 2 * 20 + 20
    height = 2 * panel_height + gap + 81 + 20
    fig, grid = figure(height, (2,1), (58,23,81,20), (0,gap/panel_height))
    draw_bankroll_panels(fig, grid, height, one_stake)

def draw_bankroll_panels(fig, grid, height, one_stake):
    root = ROOT / "one-stake" if one_stake else ROOT
    budget_targets(root, grid, CHAINS, MARKS)
    fig.text(.07,.5+(81-20)/(2*height),("Streaks gaining at least\none opening stake (%)" if one_stake else "Streaks reaching\npositive gain (%)"),rotation=90,ha="right",va="center",ma="center")
    fig.text(.545,.142*200/height,"Starting bankroll (US dollars)",ha="center")
    legend(fig, strategy_keys())
    save(fig,"../budget_one_stake" if one_stake else "../budget_targets")

if __name__ == "__main__":
    lengths()
    stakes("opening")
    stakes("all")
    boxes()
    for i,name in enumerate(["flat","martingale","dalembert"],1):
        activity(i,name)
    budget()
    budget(one_stake=True)
    (OUT / "sensitivity").mkdir(exist_ok=True, parents=True)
    overview()
