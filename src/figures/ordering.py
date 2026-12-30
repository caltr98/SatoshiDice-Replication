"""An example of the order constraints imposed by spending a transaction output."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[2]
INK = '#182B40'
BLUE = '#216598'
GREY = '#4F5F6C'


def example():
    plt.rcParams.update({'font.size': 13, 'font.family': 'DejaVu Sans', 'pdf.fonttype': 42})
    fig, ax = plt.subplots(figsize=(12, 5.85))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set(xlim=(0, 12), ylim=(-1.2, 4.65))
    ax.axis('off')

    def group(left, right, title, tint):
        box = FancyBboxPatch((left, .62), right-left, 3.8, boxstyle='round,pad=0.01,rounding_size=.12',
                             edgecolor='none', facecolor=tint)
        ax.add_patch(box)
        ax.text(left+.2, 4.08, title, weight='bold', color=INK, va='center', size=14)

    def tx(x, y, name, desc, transfer=False):
        color = GREY if transfer else BLUE
        rect = FancyBboxPatch((x-.98, y-.54), 1.96, 1.08, boxstyle='round,pad=.02,rounding_size=.09',
                              edgecolor=color, facecolor='white', linewidth=1.4)
        ax.add_patch(rect)
        ax.text(x, y+.28, name, va='center', ha='center', size=15, color=color)
        ax.text(x, y-.15, desc, va='center', ha='center', size=12, linespacing=1.25, color=INK)

    def link(left, right, text):
        arrow = FancyArrowPatch((left+1, 3.05), (right-1, 3.05), arrowstyle='-|>',
                                color=GREY, mutation_scale=14, linewidth=1.45)
        ax.add_patch(arrow)
        ax.text((left+right)/2, 3.24, text, ha='center', va='bottom', color=INK, size=12)

    group(.12, 8.82, 'Block $h$', '#EDF4FA')
    group(9.03, 11.88, 'Block $h+1$', '#E7F5EF')
    tx(1.48, 3.05, 'x₁', 'Input 10 from $a$\nStake 1')
    tx(4.44, 3.05, '$y$', 'Transfer 9 to $b$\nNo wager', True)
    tx(7.4, 3.05, 'x₂', 'Input 9 from $b$\nStake 1')
    tx(10.47, 3.05, 'x₄', 'Two stakes of 1\nChange 6')
    tx(1.48, 1.5, 'x₃', 'Stake 2 from 4\nChange 2 to $a$')
    for start, end, amount in ((1.48, 4.44, '9'), (4.44, 7.4, '9'), (7.4, 10.47, '8')):
        link(start, end, amount)
    ax.text(2.84, 1.53, 'The block lists wagers x₂, x₃, x₁. Only x₁ and x₃\ncan come first. The reference order chooses x₃\nbecause it appears earlier in the block.',
            color=INK, ha='left', va='center', linespacing=1.35)
    ax.text(10.47, 1.55, 'One transaction\ngroups the two bets\ninto one wager.',
            ha='center', va='center', color=INK, linespacing=1.35)
    for x, label, order, colour in (
            (2, 'Reference order', 'x₃   →   x₁   →   x₂   →   x₄', BLUE),
            (6, 'Admissible order', 'x₁   →   x₃   →   x₂   →   x₄', GREY),
            (10, 'Admissible order', 'x₁   →   x₂   →   x₃   →   x₄', GREY)):
        ax.text(x, .23, label, ha='center', va='center', weight='bold', color=colour)
        ax.text(x, -.21, order, ha='center', va='center', color=colour, size=15)
    ax.plot([.23,11.77],[-.56,-.56],color='#C8D1DD',lw=.8)
    ax.text(.23, -.87, 'Numbered arrows show outputs spent by later transactions. Amounts use arbitrary units and omit transaction fees.',
            color=GREY, size=12, va='center')
    out = ROOT/'work/figures/ordering-utxo.pdf'
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, metadata={'CreationDate': None})
    plt.close(fig)


if __name__ == '__main__':
    example()
