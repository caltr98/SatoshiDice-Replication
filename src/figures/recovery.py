"""Grouped review tables are the sole inputs to the three journal plots."""
from pathlib import Path
import csv
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg

base=Path(__file__).resolve().parents[2]/'results'/'recovery'
figs=base.parents[1]/'work'/'figures'
figs.mkdir(exist_ok=True,parents=True)
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.titlesize':12,
    'axes.labelsize':12,'axes.linewidth':.75,'axes.axisbelow':True,'legend.fontsize':12,
    'xtick.labelsize':12,'ytick.labelsize':12,'xtick.major.pad':2,'ytick.major.pad':2,
    'xtick.major.size':3,'ytick.major.size':3,'pdf.fonttype':42,'legend.framealpha':1})
chains=('BTC','BCH')
names=('Bitcoin','Bitcoin Cash')
rules=('Flat Betting','Martingale',"D'Alembert")
blue,orange,green='#387eb8','#ff8300','#30804a'
palette=(blue,orange,green)
width=464
def data(file):
    with (base/'results'/file).open() as f:
        return list(csv.DictReader(f))
def frame(height,rows,left,bottom,top,gap):
    fig,ax=plt.subplots(rows,2,figsize=(width/72,height/72),squeeze=False)
    fig.subplots_adjust(left/width,bottom/height,1-15/width,1-top/height,.15,gap)
    return fig,ax
def export(fig,name):
    canvas=FigureCanvasAgg(fig)
    canvas.draw()
    renderer=canvas.get_renderer()
    for t in fig.findobj(mpl.text.Text):
        if not t.get_text() or not t.get_visible():continue
        b=t.get_window_extent(renderer)
        if b.width and b.height and (b.x0<-1 or b.y0<-1 or b.x1>fig.bbox.width+1 or b.y1>fig.bbox.height+1):
            raise ValueError(f"{name} text outside plot {t.get_text()} {b}")
        assert t.get_fontsize()>=12
    fig.savefig(figs/(name+'.pdf'),metadata={'CreationDate':None,'ModDate':None},dpi=300)
    fig.savefig(figs/(name+'.png'),dpi=160)
    plt.close(fig)
def panel(ax,labels,title,left):
    ax.set(xlim=(0,100),ylim=(-.53,len(labels)-.47),xticks=[0,25,50,75,100])
    ax.set_yticks(range(len(labels)-1,-1,-1), labels if left else ['']*len(labels))
    ax.set_title(title,weight='bold',pad=5)
    ax.tick_params(axis='y',length=0,pad=5)
    ax.grid(axis='x',color='.8',linewidth=.55)
def legend(fig,labels,colors,cols,bottom=.012):
    patches=[Patch(color=c,label=x) for c,x in zip(colors,labels)]
    fig.legend(handles=patches,loc='lower center',bbox_to_anchor=(.5,bottom),
        ncol=cols,borderaxespad=0,columnspacing=.94,handlelength=1.05,handletextpad=.4,edgecolor='.4',borderpad=.32)
def stacked(ax,rows,keys,colors,den,mark=False):
    offset=np.zeros(3)
    for k,color in zip(keys,colors):
        x=np.array([100*int(r[k])/int(r[den]) for r in rows])
        ax.barh([2,1,0],x,left=offset,color=color,height=.66)
        if mark and k=='open_n':
            for y,v in zip([2,1,0],x):
                ax.text(v/2,y,f'{v:.1f}%',color='white',ha='center',va='center',fontsize=12)
        offset+=x
    np.testing.assert_allclose(offset,100)
def recovery():
    rows=data('recovery.csv')
    fig,grid=frame(163,1,89,61,22,0)
    colors=(blue,green)
    for j,c in enumerate(chains):
        part=[r for r in rows if r['chain']==c and r['rule']!='0']
        assert [int(r['rule']) for r in part]==[1,2,3]
        panel(grid[0,j],rules,names[j],j==0)
        for row in part:
            row['closed']=int(row['profitable'])+int(row['even'])
        stacked(grid[0,j],part,['open_n','closed'],colors,'eligible_n',True)
    fig.text(.579,.187,'Recovery streaks (%)',ha='center')
    legend(fig,['Open','Closed'],colors,2)
    export(fig,'recovery')
def funding():
    rows=data('figure11.csv')
    fig,grid=frame(322,2,89,114,22,.55)
    colors=('#383838',orange,blue,'#925271','#80c7b5',green)
    keys=('empty_n','below_min','short_n','outside','changed_only','unchanged')
    for i,stage in enumerate(('wager','settlement')):
        for j,c in enumerate(chains):
            part=[r for r in rows if r['chain']==c and int(r['pt'])==i]
            assert [int(r['rule']) for r in part]==[1,2,3]
            panel(grid[i,j],rules,names[j]+' at '+stage,j==0)
            stacked(grid[i,j],part,keys,colors,'n')
    fig.text(.579,.26,'Open streaks (%)',ha='center')
    labels=['Zero wallet\nbalance','Balance below\nminimum stake','Cannot afford to\ncontinue the streak','Lowest prize\nexceeds strategy’s\nupper limit','Must change\nmultipliers or\nstake allocation','Stopped while able\nto keep multipliers\nand stake allocation']
    order=[0,3,1,4,2,5]
    legend(fig,[labels[k] for k in order],[colors[k] for k in order],3)
    for t in fig.legends[-1].get_texts():
        t.set_linespacing(1)
    export(fig,'budget_continuation_pool')
def timing():
    rows=data('figure12.csv')
    labels=['Zero wallet\nbalance','Balance below\nminimum stake','Cannot afford to\ncontinue the streak','Lowest prize\nexceeds strategy’s\nupper limit','Must change\nmultipliers or\nstake allocation','Stopped while able\nto keep multipliers\nand stake allocation']
    fig,grid=frame(353,1,138,91,22,0)
    for j,c in enumerate(chains):
        ax=grid[0,j]
        panel(ax,labels,names[j],j==0)
        for t in ax.get_yticklabels():t.set_linespacing(1)
        for k in range(3):
            part={int(r['status']):r for r in rows if r['chain']==c and int(r['rule'])==k+1}
            y=np.arange(5,-1,-1)+(1-k)*.245
            cells=[part[q] for q in (0,1,2,5,3,4)]
            share=np.array([100*int(r['no_later'])/int(r['n']) for r in cells])
            none=np.array([100*int(r['no_next'])/int(r['n']) for r in cells])
            earlier=np.array([100*int(r['earlier_only'])/int(r['n']) for r in cells])
            np.testing.assert_allclose(share,none+earlier)
            ax.barh(y,share,height=.21,color=palette[k])
            ax.vlines(none,y-.11,y+.11,color='black',linewidth=1.2,zorder=3,clip_on=False)
    fig.text(.621,.155,'No wager after settlement (%)',ha='center')
    legend(fig,rules,palette,3,.064)
    fig.text(.5,.015,'Black marks show the share with no further wager on record.',ha='center')
    export(fig,'post_settlement_pool')
if __name__=='__main__':
    recovery()
    funding()
    timing()
