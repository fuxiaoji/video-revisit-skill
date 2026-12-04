"""One fixed base page and a page of additional observed visual states."""
from fractions import Fraction
from io import BytesIO
from pathlib import Path
import re
from uuid import uuid4

import av
import numpy as np
from PIL import Image, ImageDraw, ImageOps

from .timeline import compact_trajectory, encode_runs, length_estimate, normalize


def ocr_terms(pts, time_base, rows):
    """Match the V5 filter and associate OCR to its nearest observed frame."""
    by_pts = {}
    for row in rows:
        p = row.get('pts')
        if p is None or row.get('confidence', 0.) < .82 or (row.get('boundary') and not row.get('centered')):
            continue
        by_pts.setdefault(p, set()).update(re.findall(r'[a-z0-9]+', row['text'].lower()))
    aliases = {}
    radius = .47 / float(Fraction(time_base))
    for p, tokens in by_pts.items():
        if len(tokens) >= 3:
            i = int(np.argmin(np.abs(pts - p)))
            if abs(pts[i] - p) < radius:
                aliases.setdefault(i, set()).update(tokens)
    return aliases


def comparable(affinity, aliases):
    for i, words in aliases.items():
        for j, other in aliases.items():
            if len(words & other) / len(words | other) < .24:
                affinity[i, j] = -np.inf
    return affinity


def uniform_indices(seconds, candidates, size, duration):
    if size > len(candidates):
        raise ValueError('Not enough observed candidate frames')
    remaining = list(candidates)
    result = []
    for t in (np.arange(size) + .5) * duration / size:
        choice = min(remaining, key=lambda i: abs(seconds[i] - t))
        remaining.remove(choice)
        result.append(choice)
    return result


def select_extra(vectors,pts,data,ocr,size,method='gain',balanced=True,relevance=None):
    """Greedy weighted marginal coverage, followed by a temporal fallback for zero gains."""
    observations = data['observations']
    original = {int(p): i for i, p in enumerate(pts)}
    if [int(p) for p in pts] != [r['pts'] for r in observations]:
        raise ValueError('Frozen index and observation timeline differ')
    if method not in ('gain','uniform','focused') or not 1 <= size <= 16:
        raise ValueError('Use gain, uniform, or focused with 1 to 16 added anchors')
    previous = {original[a['pts']] for a in data['dictionary']}
    seconds = np.array([r['seconds'] for r in observations])
    candidates = [i for i in range(len(pts)) if i not in previous]
    affinity = normalize(vectors) @ normalize(vectors).T
    comparable(affinity, ocr_terms(pts,data['time_base'],ocr))
    coverage = affinity >= data['threshold']
    was_unknown = np.array([r['code']=='?' for r in observations])
    unknown = was_unknown.copy()
    bins = np.minimum(7, (np.maximum(0,seconds) * 8 / max(data['duration_s'],1e-6)).astype(int))
    weights = 1/np.bincount(bins,minlength=8)[bins] if balanced else np.ones(len(pts))
    if method=='focused' and relevance is not None:
        score=np.array(relevance,dtype=float)
        z=(score-np.median(score))/max(.02,float(np.std(score)))
        weights*=.15+np.exp(1.2*np.clip(z,-2,2.5))
    evenly = uniform_indices(seconds,candidates,size,data['duration_s'])
    chosen = []
    if method != 'uniform':
        for _ in range(size):
            gain = np.sum(coverage * (unknown * weights)[:,None],axis=0)
            gain[list(previous) + chosen] = -np.inf
            top = int(np.argmax(gain))
            if gain[top] <= 0:
                top = next((i for i in evenly if i not in chosen),None)
                if top is None:
                    top = next(i for i in candidates if i not in chosen)
            chosen.append(top)
            unknown &= ~coverage[:,top]
    else:
        chosen = evenly
    chosen = sorted(chosen)
    similarity = affinity[:,chosen]
    where = np.argmax(similarity,axis=1)
    best = similarity[np.arange(len(pts)),where]
    recovered = was_unknown & (best>=data['threshold'])
    start = len(data['dictionary'])+1
    extra = [{'code':f'G{start+j:02d}','pts':int(pts[i]),'seconds':float(seconds[i]),
              'index_row':i,'page':2,'slot':j+1} for j,i in enumerate(chosen)]
    updated = [dict(r, code=extra[where[i]]['code'], assigned_cosine=float(best[i])) if recovered[i] else r
               for i,r in enumerate(observations)]
    step = float(data['sample_step_s'])
    ticks = float(Fraction(data['time_base']))
    runs,gaps=encode_runs(pts,[r['code'] for r in updated],round((1.65*step+.3)/ticks))
    return {**data,'dictionary':[*data['dictionary'],*extra], 'observations':updated,'runs':runs,'gaps':gaps,
            'added':extra,'matched_before':int((~was_unknown).sum()),'newly_matched':int(recovered.sum()),
            'matched_after':int((~was_unknown|recovered).sum()),'known_fraction':float((~was_unknown|recovered).mean())}


def trace(data,relevance,text='',spread=False):
    add=data['added']; base=data['dictionary'][:-len(add)]
    slots=[r['slot'] for r in base]
    details=(f"Page 1: G01–{base[-1]['code']} label cells 1–{len(base)} in row order"
             if slots==list(range(1,len(base)+1)) else
             'Page 1 row-major cells ' + ' '.join(f"{r['code']}={r['slot']}" for r in base))
    details+=f". Page 2: {add[0]['code']}–{add[-1]['code']} label cells 1–{len(add)} in row order"
    priority=np.asarray(relevance).copy()
    codes={a['code'] for a in add}
    priority+=.65*np.array([r['code'] in codes for r in data['observations']])
    description, indices = compact_trajectory(data,priority,268-length_estimate(text),short=bool(text),
                                               spread=spread,anchor_label=details)
    return description + (' '+text if text else ''),indices


def frame_rgb(frame):
    """Use the original V5 letterboxed 336×192 frame representation."""
    scale=min(336/frame.width,192/frame.height)
    src=frame.reformat(width=max(2,round(frame.width*scale)//2*2),
                       height=max(2,round(frame.height*scale)//2*2),format='rgb24').to_ndarray()
    canvas=np.zeros((192,336,3),np.uint8)
    x=(336-src.shape[1])//2; y=(192-src.shape[0])//2
    canvas[y:y+src.shape[0],x:x+src.shape[1]]=src
    return Image.fromarray(canvas)


def sample_jpegs(video, pts, cache):
    cache=Path(cache)
    cache.mkdir(parents=True,exist_ok=True)
    output={p:cache/f'{p}.jpg' for p in sorted(set(int(i) for i in pts))}
    missing=[p for p,path in output.items() if not path.is_file()]
    if missing:
        with av.open(str(video)) as container:
            stream=container.streams.video[0]
            stream.thread_count=1
            base=float(stream.time_base)
            for p in missing:
                container.seek(max(0,int(p-.15/base)),stream=stream,backward=True)
                for frame in container.decode(stream):
                    if frame.pts is None or frame.pts<p:
                        continue
                    if frame.pts==p:
                        temp=output[p].with_name(f'{p}.{uuid4().hex}.tmp')
                        frame_rgb(frame).save(temp,format='JPEG',quality=91)
                        temp.replace(output[p])
                    break
    missing=[p for p,path in output.items() if not path.is_file()]
    if missing:
        raise ValueError(f'Original video could not return exact PTS {missing}')
    return output


def page(anchors,frames,path,full=True):
    """Render one 4×4 V5-style JPEG; absent cells stay blank."""
    canvas=Image.new('RGB',(1280,800 if full else 200*((len(anchors)+3)//4)),(15,15,15))
    pen=ImageDraw.Draw(canvas)
    for i,a in enumerate(anchors):
        with Image.open(frames[a['pts']]) as source:
            image=ImageOps.contain(source.convert('RGB'),(320,180))
        x,y=i%4*320,i//4*200
        canvas.paste(image,(x+(320-image.width)//2,y+(180-image.height)//2))
        pen.text((x+6,y+182),f"{a['seconds']:.2f}s  {a.get('code','global')}",fill='white')
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    mem=BytesIO();canvas.save(mem,format='JPEG',quality=90)
    path.write_bytes(mem.getvalue())
    return str(path)
