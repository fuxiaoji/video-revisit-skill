"""Recompute and plot the archived five-reader common bridge panel."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import fmean

READERS = {
    'deepseek': 'DeepSeek Flash',
    'minimax': 'MiniMax M3',
    'glm-5.3-flash': 'GLM-5.3-Flash',
    'glm-5.4': 'GLM-5.4',
    'sol': 'GPT-6.2 Sol (Codex)',
}
ARMS = {'A': 'U16', 'C': 'Upstream', 'E': 'Balanced'}


def common_panel(path):
    claims = defaultdict(dict)
    with path.open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            if row['status']=='received' and row['input']:
                per_arm = claims[row['model'],row['arm']]
                if row['question'] in per_arm:
                    raise ValueError(f'Duplicate response for {row["model"]}/{row["arm"]}/{row["question"]}')
                per_arm[row['question']] = row
    common = sorted(set.intersection(*(set(claims[m,a]) for m in READERS for a in ARMS)))
    if not common:
        raise ValueError('No common question ID across the declared readers and arms')
    counts = {}
    for model in READERS:
        stats = {}
        for arm in ARMS:
            subset = [claims[model,arm][identifier] for identifier in common]
            stats[ARMS[arm]] = dict(correct=sum(r['correct']=='True' for r in subset),
                                    input=fmean(int(r['input']) for r in subset))
        stats['saved_percent'] = 100*(1-stats['Balanced']['input']/stats['Upstream']['input'])
        counts[model] = stats
    sources = {claims['deepseek','A'][q]['source'] for q in common}
    return counts,len(common),len(sources),[claims[m,a][q] for m in READERS for a in ARMS for q in common]


def draw(destination, counts, n, sources):
    import matplotlib as mpl
    mpl.use('Agg')
    import matplotlib.pyplot as plt

    with mpl.rc_context({'font.family':'DejaVu Sans','font.size':10,'pdf.fonttype':42,'svg.fonttype':'none',
                         'text.color':'#14232F','axes.labelcolor':'#223A4B','axes.edgecolor':'#9BAAB3'}):
        fig,(ax,score) = plt.subplots(1,2,figsize=(8.5,3.25),gridspec_kw={'width_ratios':(4.1,1.5)})
        fig.subplots_adjust(left=.24,right=.97,bottom=.21,top=.74,wspace=.1)
        c = '#006979'
        values = [counts[model]['saved_percent'] for model in READERS]
        y = list(range(len(values)))
        ax.barh(y, values, height=.54, color=c, zorder=3)
        for index,percent in enumerate(values):
            ax.text(percent+1.4,index,f'{percent:.1f}%',va='center',weight='bold',fontsize=10)
        ax.set(xlim=(0,95),xticks=(0,20,40,60,80),yticks=y,yticklabels=list(READERS.values()),
               xlabel='Fewer input tokens relative to upstream (%)',ylim=(len(y)-.45,-.55))
        ax.tick_params(length=0,pad=8)
        ax.grid(axis='x',color='#E1E8EC')
        ax.spines[['top','right','left']].set_visible(False)
        score.set(xlim=(0,1),ylim=ax.get_ylim()); score.set_axis_off()
        score.text(.5,1.03,'Correct answers',ha='center',transform=score.transAxes,weight='bold')
        for index,model in enumerate(READERS):
            a = counts[model]
            score.text(.36,index,f'{a["Balanced"]["correct"]}/{n}',va='center',ha='center',color=c,weight='bold')
            score.text(.75,index,f'{a["Upstream"]["correct"]}/{n}',va='center',ha='center',color='#334B5A')
        score.text(.36,-.13,'Balanced',ha='center',size=8,transform=score.transAxes)
        score.text(.75,-.13,'Upstream',ha='center',size=8,transform=score.transAxes)
        fig.text(.04,.91,'How many input tokens does JointHD save?',fontsize=17,weight='bold')
        fig.text(.04,.82,f'Same {n} questions from {sources} videos, across all five readers',fontsize=10,color='#334B5A')
        fig.savefig(destination,facecolor='white',dpi=250)
        plt.close(fig)
        if destination.suffix.lower()=='.svg':
            svg=destination.read_text(encoding='utf-8')
            destination.write_text('\n'.join(line.rstrip() for line in svg.splitlines())+'\n',encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rows',type=Path)
    parser.add_argument('figure',type=Path)
    parser.add_argument('--export-common',type=Path)
    args = parser.parse_args()
    stats,n,sources,rows=common_panel(args.rows)
    if args.export_common:
        with args.export_common.open('w',encoding='utf-8',newline='') as f:
            fields=('model','question','source','arm','status','correct','input','output','cny')
            writer=csv.DictWriter(f,fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    draw(args.figure,stats,n,sources)
    for model,row in stats.items():
        print(READERS[model],row)


if __name__=='__main__':
    main()
