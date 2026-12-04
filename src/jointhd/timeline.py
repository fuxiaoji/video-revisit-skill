"""Question-conditioned packing of a lossless, timestamped sequence of sample codes."""
from collections import Counter
from dataclasses import asdict, dataclass
import re

import numpy as np


@dataclass
class Run:
    code: str
    first_pts: int
    last_pts: int
    sample_count: int


def normalize(vec):
    vec=np.asarray(vec,dtype=np.float32)
    return vec/np.maximum(np.linalg.norm(vec,axis=-1,keepdims=True),1e-8)


def assign(samples, anchors, threshold, veto=None):
    similarities=normalize(samples) @ normalize(anchors).T
    comparable=np.where(veto,-np.inf,similarities) if veto is not None else similarities
    i=np.argmax(comparable,axis=1)
    scores=comparable[np.arange(len(i)),i]
    return np.where(scores>=threshold,i,-1), similarities.max(axis=1),scores


def encode_runs(pts,codes,max_gap_ticks):
    if len(pts)!=len(codes) or any(b<=a for a,b in zip(pts,pts[1:])):
        raise ValueError('Source observations must have unique increasing PTS')
    output,gaps=[],[]
    for raw,code in zip(pts,codes):
        p=int(raw)
        if output and p-output[-1].last_pts>max_gap_ticks:
            gaps.append({'after_pts':output[-1].last_pts,'before_pts':p})
        if output and code==output[-1].code and p-output[-1].last_pts<=max_gap_ticks:
            output[-1].last_pts=p
            output[-1].sample_count+=1
        else:
            output.append(Run(code,p,p,1))
    return [asdict(x) for x in output],gaps


def select_anchors(samples,candidates,budget,protected=(),threshold=.85):
    """Greedy facility coverage with already selected temporal anchors."""
    if len(candidates)>128:
        raise ValueError('Cap the local candidate representatives at 128')
    if not 0<=len(set(protected))<=budget<=len(candidates):
        raise ValueError('Invalid dictionary budget')
    score=normalize(samples) @ normalize(candidates).T
    value=np.maximum(0,score-threshold)
    chosen=list(dict.fromkeys(protected))
    covered=value[:,chosen].max(axis=1) if chosen else np.zeros(len(samples))
    while len(chosen)<budget:
        gains=np.maximum(value-covered[:,None],0).sum(axis=0)
        gains[chosen]=-np.inf
        i=int(np.argmax(gains))
        chosen.append(i);covered=np.maximum(covered,value[:,i])
    return chosen


def length_estimate(text):
    terms=re.findall(r"[A-Za-z]+|\d+|[^\sA-Za-z\d]",text)
    return sum(max(1,(len(t)+5)//7) for t in terms)


def stamp(seconds):
    seconds=max(0.,float(seconds))
    whole=int(seconds)
    return f'{whole//60:02d}:{whole%60:02d}'


def span(a,b):
    return stamp(a) if stamp(a)==stamp(b) else f'{stamp(a)}-{stamp(b)}'


def compact_trajectory(data,relevance,budget,short=False,spread=False,anchor_label=None):
    t=np.asarray([v['seconds'] for v in data['observations']])
    codes=[v['code'] for v in data['observations']]
    slots=[r['slot'] for r in data['dictionary']]
    anchor_map=(f"G01–G{len(slots):02d} label cells 1–{len(slots)} in row order" if slots==list(range(1,len(slots)+1))
                else 'Row-major cell IDs '+ ' '.join(f"{r['code']}={r['slot']}" for r in data['dictionary']))
    heading=f"{anchor_label or anchor_map}. Codes mean visually similar samples only. '?' is unmatched. They do not establish continuous states or identify or count events."
    edges=np.linspace(0,data['duration_s'],4 if short else 5)
    broad=[]
    for left,right in zip(edges,edges[1:]):
        c=Counter(code for s,code in zip(t,codes) if left<=s<right)
        best=c.most_common(1 if short else 2)
        n=sum(c.values())
        items=' '.join(f'{code}:{m}' for code,m in best)
        other=n-sum(m for _,m in best)
        if other:items+=f' +{other}'
        broad.append(f'{span(left,right)} {items or "no samples"}')
    coarse='Sample tallies (not durations): '+'; '.join(broad)+'.'
    if short:
        coarse='Sample tallies: '+'; '.join(broad)+'.'
    points={r['pts']:i for i,r in enumerate(data['observations'])}
    run_info=[]
    for i,r in enumerate(data['runs']):
        a,b=points[r['first_pts']],points[r['last_pts']]
        priority=float(.77*np.max(relevance[a:b+1])+.23*np.mean(relevance[a:b+1]))
        if r['code']!='?':priority+=.42
        label=f"{span(t[a],t[b])} {r['code']}"+(f" x{r['sample_count']}" if r['sample_count']>1 else '')
        run_info.append((priority,i,label))
    fine=[]
    # Runs omitted from the prompt remain explicit through the count and full local file.
    caveat=f"Selected runs, of {len(run_info)} total, {len(data['gaps'])} unsampled gaps:"
    policy=[heading,coarse,caveat]
    if length_estimate(' '.join(policy))>budget-10:
        policy=[heading,caveat]
    priority_order = sorted(run_info,key=lambda r:(-r[0],r[1]))
    if spread:
        bands = [[] for _ in range(4)]
        for record in priority_order:
            observed = data['runs'][record[1]]['first_pts']
            band = min(3,int(4*max(0,t[points[observed]])/max(data['duration_s'],1e-6)))
            bands[band].append(record)
        priority_order = [bands[b][i] for i in range(max(map(len,bands),default=0))
                          for b in (0,3,1,2) if i<len(bands[b])]
    for _,i,label in priority_order:
        draft='; '.join(x[1] for x in sorted([*fine,(i,label)]))
        if length_estimate(' '.join(policy+[draft]))<=budget:
            fine.append((i,label))
    return ' '.join(policy+['; '.join(label for _,label in sorted(fine)) or 'none shown']),[i for i,_ in sorted(fine)]


def self_test():
    r,g=encode_runs([0,1,2,12,13,14],['G01','G01','?','?','G02','G02'],2)
    assert [x['sample_count'] for x in r]==[2,1,1,2] and g==[{'after_pts':2,'before_pts':12}]
    a,_,_=assign([[1,0],[0,1]],[[1,0],[0,1]],.85,[[True,False],[False,False]])
    assert a.tolist()==[-1,1]
    assert select_anchors([[1,0],[0,1]],[[1,0],[0,1]],2,[1])==[1,0]
    print('RLE gap preservation, unknown/state veto and bounded dictionary coverage pass')


if __name__=='__main__':
    self_test()
