"""Find observed dictionary occurrences and build chapter directories."""
from collections import Counter
from pathlib import Path

from .media import read_json
from .reader import terms


def load_timeline(path, video_sha256):
    manifest=read_json(path)
    if (manifest.get('video_sha256') or manifest.get('source_sha256'))!=video_sha256:
        raise ValueError('The evidence pack belongs to another source video')
    if not manifest.get('timeline'):
        raise ValueError('Create a Balanced or Quality pack that includes the sampled timeline')
    return read_json(Path(path).parent / manifest['timeline'])


def occurrences(timeline, code):
    code=code.upper()
    anchors=[*timeline['dictionary'],*timeline.get('added',[])]
    if code not in {item['code'] for item in anchors}:
        raise ValueError(f'{code} is absent from the evidence pack')
    points={row['pts']:row['seconds'] for row in timeline['observations']}
    return [{'occurrence':index,'code':code,'first_pts':run['first_pts'],'last_pts':run['last_pts'],
             'first_seconds':points[run['first_pts']],'last_seconds':points[run['last_pts']],
             'sample_count':run['sample_count']}
            for index,run in enumerate((r for r in timeline['runs'] if r['code']==code),1)]


def chapters(timeline, notes, query, step=900):
    keywords=terms(query)
    duration=float(timeline['duration_s'])
    rows=[]
    for start in range(0,max(1,int(duration+1)),step):
        if start>=duration:break
        end=min(start+step,duration)
        sample=[r for r in timeline['observations'] if start<=r['seconds']<end]
        carry=[n for n in notes if n['start']<end and n['end']>=start and (not keywords or terms(n['text']) & keywords)]
        if keywords and not carry:continue
        rows.append({'start_seconds':start,'end_seconds':end,'sample_counts':dict(Counter(r['code'] for r in sample)),
                     'first_observed_pts':sample[0]['pts'] if sample else None,
                     'last_observed_pts':sample[-1]['pts'] if sample else None,'notes':carry[:4]})
    return rows
