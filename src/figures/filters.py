"""Plot the retained samples and the dollar returns from the reference order."""
from pathlib import Path
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[2]
LABELS = ['Full sample','Raise > 5%','Excl. top 1%','Settled raise']
PROGRESSIONS = {2:("Martingale","#ff8300"),3:("D'Alembert","#30804a")}


def load():
    data=ROOT/'results/ledger'
    with (data/'order-sensitivity/ranges.csv').open() as stream:
        metrics={(r['chain'],int(r['rule']),r['metric']):float(r['reference'])
                for r in csv.DictReader(stream) if r['reference']}
    for chain in ('BTC','BCH'):
        with (data/'out'/f'{chain}0-results.csv').open() as stream:
            for row in csv.DictReader(stream):
                rule=int(row['rule'])
                if rule not in PROGRESSIONS:
                    continue
                total=float(row['streaks'])
                for i,key in enumerate(('', 'strict.', 'omit_top1.', 'either.')):
                    count=metrics[chain,rule,key+'n'] if key else total
                    roi=metrics[chain,rule,key+'roi'] if key else float(row['roi'])
                    yield chain,rule,i,LABELS[i],int(count),100*count/total,roi


def draw():
    dest=ROOT/'work/figures/pula/sensitivity'
    dest.mkdir(exist_ok=True,parents=True)
    values=list(load())
    with (dest/'filters.csv').open('w',newline='') as stream:
        out=csv.writer(stream,lineterminator='\n')
        out.writerow(['chain','rule','index','sample','streaks','retained_pct','roi_usd_pct'])
        out.writerows(values)
    plt.rcParams.update({'font.size':12,'pdf.fonttype':42,'axes.spines.top':False,
        'axes.spines.right':False,'axes.axisbelow':True})
    fig,axes=plt.subplots(2,2,figsize=(11,7))
    for j,chain in enumerate(('BTC','BCH')):
        for k,(rule,(name,color)) in enumerate(PROGRESSIONS.items()):
            rows=[r for r in values if r[0]==chain and r[1]==rule]
            y=np.arange(len(rows)-1,-1,-1)+(0.5-k)*.38
            for i,ax in enumerate(axes[:,j]):
                x=[r[6-i] for r in rows]
                bars=ax.barh(y,x,height=.36,color=color)
                labels=[f'{v:.2f}%' for v in x] if i==0 else [f'{r[4]:,}' for r in rows]
                ax.bar_label(bars,labels,padding=3,fontsize=12)
                ax.set_yticks(np.arange(len(rows)-1,-1,-1),LABELS if j==0 else [])
                ax.set_title(chain+(' return in USD (%)' if i==0 else ' streaks retained (%)'),weight='bold')
                ax.set_xlim((-43,0) if i==0 else (0,135))
                ax.set_xticks([-30,-20,-10,0] if i==0 else [0,25,50,75,100])
                ax.xaxis.grid(color='#e0e5eb')
                ax.tick_params(axis='y',length=0)
                ax.spines['left'].set_visible(False)
    fig.legend(handles=[Patch(color=c,label=name) for name,c in PROGRESSIONS.values()],
               ncols=2,frameon=False,loc='lower center')
    fig.tight_layout(rect=(0,.06,1,1))
    fig.savefig(dest/'filters.pdf',metadata={'CreationDate':None})
    plt.close(fig)


if __name__=='__main__':
    draw()
