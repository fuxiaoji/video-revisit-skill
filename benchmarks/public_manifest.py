"""Normalize frozen official annotations and stage complete Video-MME ZIP members."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import zlib

import requests
from jointhd.media import probe, read_at, seconds, write_json

VISUAL_PROTOCOL = 'portable-atlas16-visual-v1'
MME_COMMIT = 'ead1408f75b618502df9a1d8e0950166bf0a2a0b'
CHUNK = 4 * 1024 * 1024


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for data in iter(lambda: f.read(CHUNK), b''):
            h.update(data)
    return h.hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def choices(options):
    if isinstance(options, str):
        options = options.splitlines()
    return [re.sub(r'^\(?[A-H][.\)]\s+', '', option).strip() for option in options]


def annotations(folder):
    import pyarrow.parquet as pq

    def row(dataset, split, qid, source, duration, task, prompt, options, answer, **extra):
        options = choices(options)
        if len(options) < 2 or answer and answer not in 'ABCDEFGH'[:len(options)]:
            raise ValueError(f'Invalid official answer for {dataset}/{qid}')
        return dict(dataset=dataset, official_split=split, question_id=str(qid), source_id=str(source),
                    duration_group=duration, task_type=task, question=prompt.strip(), options=options,
                    gold=answer, **extra)

    for item in pq.read_table(folder/'videomme.parquet').to_pylist():
        yield row('Video-MME', 'test', item['question_id'], item['videoID'], item['duration'],
                  item['task_type'], item['question'], item['options'], item['answer'],
                  official_video_id=item['video_id'], domain=item['domain'], sub_category=item['sub_category'])
    for path in sorted(folder.glob('mlvu-*.json')):
        task_file = path.stem.removeprefix('mlvu-')
        for number, item in enumerate(load(path)):
            matches = [i for i, x in enumerate(item['candidates']) if x == item['answer']]
            labels = [chr(65 + i) for i in matches if item['answer']]
            yield row('MLVU', 'dev', f'{task_file}:{number}', f'{task_file}/{item["video"]}',
                      length_group(item['duration']), item['question_type'], item['question'],
                      item['candidates'], labels[0] if len(labels)==1 else '', gold_candidates=labels,
                      official_duration_s=item['duration'])
    val = folder/'longvideobench.json'
    if val.is_file():
        for item in load(val):
            yield row('LongVideoBench', 'val', item['id'], item['video_id'], str(item['duration_group']),
                      item['question_category'], item['question'], item['candidates'],
                      chr(65 + int(item['correct_choice'])), official_media=item['video_path'],
                      official_duration_s=item['duration'])
    with (folder/'lvbench.jsonl').open(encoding='utf-8') as f:
        for item in map(json.loads, f):
            duration = item['video_info']['duration_minutes'] * 60
            for question in item['qa']:
                fields = re.split(r'(?m)^\([A-D]\)\s*', question['question'])
                yield row('LVBench', 'official', question['uid'], item['key'], length_group(duration),
                          question['question_type'], fields[0], fields[1:], question['answer'],
                          official_duration_s=duration)
    v2 = folder/'videomme-v2.parquet'
    if v2.is_file():
        for item in pq.read_table(v2).to_pylist():
            yield row('Video-MME-v2', 'test', item['question_id'], item['video_id'], 'unannotated',
                      [item['level'], item['second_head'], item['third_head']], item['question'],
                      item['options'], item['answer'], group_type=item['group_type'],
                      group_structure=item['group_structure'])


def length_group(duration):
    return next((label for limit, label in [(600, '<10m'), (1800, '10–30m'), (3600, '30–60m')]
                 if duration < limit), '60m+')


def measure(path, entry=None, expected=None):
    if entry:
        if path.stat().st_size != entry['bytes']:
            return None
        crc = 0
        with path.open('rb') as f:
            for block in iter(lambda: f.read(CHUNK), b''):
                crc = zlib.crc32(block, crc)
        if crc != entry['crc']:
            return None
    try:
        info = probe(path)
        duration = info['duration_s']
        if expected and abs(expected - duration) > max(2, expected * .01):
            return None
        target = max(0., duration - .5)
        tail = next(read_at(path, info, [target], small=True), None)
        if tail is None or abs(seconds(tail[0], info) - target) > 2:
            return None
    except (OSError, ValueError, RuntimeError):
        return None
    return duration


def make_manifest(root, archives, local, staged, v2_archives):
    locks = load(root/'metadata'/'annotation-lock.json')
    for item in locks.values():
        if 'sha256' in item and digest(root/'metadata'/item['file']) != item['sha256']:
            raise ValueError(f'Annotation hash differs for {item["file"]}')
    catalog = list(annotations(root/'metadata'))
    entries = {Path(x['member']).stem:x for x in load(archives)['entries']}
    entries_v2 = ({Path(x['member']).stem:x for x in load(v2_archives)['entries']} if v2_archives else {})
    candidates = defaultdict(list)
    slots = {'short':'Video-MME','medium':'Video-MME','long':'Video-MME',
             'lvbench':'LVBench','mlvu':'MLVU','videomme-v2':'Video-MME-v2'}
    for name, records in load(local).items():
        for source, path in records:
            key = source.removeprefix('videomme_v2_') if name == 'videomme-v2' else source
            candidates[(slots[name], key)].append(Path(path))
    media = {}
    groups = defaultdict(list)
    for q in catalog:
        groups[q['dataset'],q['source_id']].append(q)
    jobs = []
    for key, group in groups.items():
        dataset, source = key
        entry = entries.get(source) if dataset == 'Video-MME' else entries_v2.get(source) if dataset == 'Video-MME-v2' else None
        files = candidates.get(key, [])
        if dataset == 'Video-MME':
            files = [staged/(source+'.mp4'), *files]
        if not entry and dataset != 'LVBench':
            continue
        if any(file.is_file() for file in files):
            jobs.append((key, files, entry, group[0].get('official_duration_s')))

    def inspect(job):
        key, files, entry, expected = job
        for file in files:
            if file.is_file() and (duration := measure(file, entry, expected)) is not None:
                return key, {'video':str(file.resolve()),'duration_s':duration,
                             'media_verification':'official-zip-crc32-size-tail' if entry else 'official-key-duration-tail'}
        return key, {}

    with ThreadPoolExecutor(max_workers=4) as pool:
        media.update(pool.map(inspect,jobs))
    freeze = root/'videomme-long-first300.json'
    if freeze.is_file():
        plan = load(freeze)
        sources = plan['sources']
    else:
        long = {source: group for (dataset,source),group in groups.items()
                if dataset == 'Video-MME' and group[0]['duration_group'] == 'long'}
        sources = sorted(s for s in long if media.get(('Video-MME',s)))
        remaining = sorted((s for s in long if s not in sources),
                           key=lambda s: (entries[s]['zipped_bytes'], s))
        counts = Counter(q['task_type'] for s in sources for q in long[s])
        while len(sources) < 100:
            # Favor smaller archive members and fill underrepresented task types.
            source = min(remaining[:24],key=lambda s:(sum(counts[q['task_type']] for q in long[s]),remaining.index(s)))
            sources.append(source)
            remaining.remove(source)
            counts.update(q['task_type'] for q in long[source])
        sources = sources[:100]
        plan = {'rule':'All questions per source; pre-inference CRC-verified local sources first, then task-balanced within the 24 smallest remaining archive members.',
                'protocol':VISUAL_PROTOCOL,'sources':sources,
                'questions':[q['question_id'] for s in sources for q in long[s]]}
        if len(plan['questions']) != 300:
            raise ValueError('Video-MME Long first batch should have exactly 300 questions')
        write_json(freeze, plan)

    for q in catalog:
        key = (q['dataset'],q['source_id'])
        q.update(media.get(key,{}))
        q['protocol'] = VISUAL_PROTOCOL
        q['cohort'] = ('long-first300' if q['dataset']=='Video-MME' and q['source_id'] in sources else 'remaining')
    order = {source:i for i,source in enumerate(sources)}
    catalog.sort(key=lambda q:(q['cohort']!='long-first300',order.get(q['source_id'],9999),q['dataset'],q['question_id']))
    write_json(root/'manifest.json',catalog)
    status = defaultdict(Counter)
    for q in catalog:
        part = q['duration_group'] if q['dataset'] == 'Video-MME' else q['official_split']
        status[q['dataset']+'/'+part].update(planned=1, media=int('video' in q))
    status['Video-MME/long-first300'] = Counter(planned=len(plan['questions']),media=sum('video' in q for q in catalog if q['cohort']=='long-first300'))
    if not (root/'metadata'/'longvideobench.json').is_file():
        status['LongVideoBench/val'] = {'target':1337,'registered':0,'media':0,'status':'official-annotations-require-access'}
    write_json(root/'coverage.json',status)
    return {k:dict(v) for k,v in status.items()}


def span(client, mirror_client, url, at, count, total):
    last = at + count - 1
    mirror_url = url.replace('https://huggingface.co/','https://hf-mirror.com/',1)
    official,mirror = (client,url),(mirror_client,mirror_url)
    order = (mirror,official,mirror) if getattr(mirror_client,'archive_route_selected',False) else (official,mirror,official)
    for attempt,(session,origin) in enumerate(order):
        try:
            with session.get(origin,params={'download':'true','jointhd_range_verify':f'{at}-{last}','attempt':attempt},
                             headers={'Range':f'bytes={at}-{last}','Accept-Encoding':'identity'},
                             timeout=(8,20),stream=True) as response:
                if response.status_code == 206 and response.headers.get('Content-Range') == f'bytes {at}-{last}/{total}':
                    data = response.content
                    if len(data) == count:
                        mirror_client.archive_route_selected = session is mirror_client
                        return data
                if response.status_code in {401,403,429}:
                    raise OSError(f'Archive access returned HTTP {response.status_code}')
        except requests.RequestException:
            continue
    raise OSError(f'Official archive did not serve verified range {at}-{last} of {total}')


def fetch(source, entry, destination):
    path = destination/(source+'.mp4')
    if path.exists():
        return source, 'already staged'
    archive = f'https://huggingface.co/datasets/lmms-eval/Video-MME/resolve/{MME_COMMIT}/{entry["archive"]}'
    offset, total = entry['zip_offset'], entry['archive_size']
    compressed = path.with_suffix('.zip-member.part')
    output = path.with_suffix('.mp4.part')
    with requests.Session() as client, requests.Session() as mirror:
        mirror.trust_env = False
        raw = span(client,mirror,archive,offset,30,total)
        sig, _, flag, method, _, _, _, _, _, name, extra = struct.unpack('<IHHHHHIIIHH',raw)
        member = span(client,mirror,archive,offset+30,name,total).decode('utf8')
        if sig != 0x04034b50 or flag & 1 or method not in {0,8} or member != entry['member']:
            raise ValueError('ZIP local header does not match frozen index')
        start = offset + 30 + name + extra
        count = entry['zipped_bytes']
        previous = compressed.stat().st_size if compressed.is_file() else 0
        if previous > count:
            raise ValueError('Staged compressed member exceeds official length')
        with compressed.open('ab') as sink:
            block = 4 * 1024 * 1024
            for at in range(previous,count,block):
                sink.write(span(client,mirror,archive,start+at,min(block,count-at),total))
    decoder = zlib.decompressobj(-15) if method == 8 else None
    crc = 0
    with compressed.open('rb') as src, output.open('wb') as sink:
        for data in iter(lambda:src.read(CHUNK),b''):
            decoded = decoder.decompress(data) if decoder else data
            sink.write(decoded)
            crc = zlib.crc32(decoded,crc)
        if decoder:
            tail = decoder.flush()
            sink.write(tail)
            crc = zlib.crc32(tail,crc)
    if crc != entry['crc'] or output.stat().st_size != entry['bytes']:
        raise ValueError('Official archive member failed size or CRC verification')
    output.replace(path)
    compressed.unlink()
    return source, 'downloaded and verified'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--zip-index',type=Path,required=True)
    p.add_argument('--v2-zip-index',type=Path)
    p.add_argument('--local-candidates',type=Path,required=True)
    p.add_argument('--staged',type=Path,required=True)
    p.add_argument('--fetch',type=int,default=0)
    p.add_argument('--fetch-scope',choices=['long-first300','long','medium','short'],default='long-first300')
    args = p.parse_args()
    print(json.dumps(make_manifest(args.root,args.zip_index,args.local_candidates,args.staged,args.v2_zip_index),ensure_ascii=False),flush=True)
    if args.fetch:
        manifest = load(args.root/'manifest.json')
        members = {Path(x['member']).stem:x for x in load(args.zip_index)['entries']}
        wanted = dict.fromkeys(q['source_id'] for q in manifest if q['dataset']=='Video-MME'
                               and args.fetch_scope in (q['cohort'],q['duration_group']) and 'video' not in q)
        if args.fetch_scope != 'long-first300':
            wanted = sorted(wanted,key=lambda source:(members[source]['zipped_bytes'],source))
        args.staged.mkdir(parents=True,exist_ok=True)
        free = shutil.disk_usage(args.staged).free
        planned = []
        for source in list(wanted)[:args.fetch]:
            entry = members[source]
            free -= entry['bytes'] + entry['zipped_bytes']
            if free < 3 * 1024**3:
                break
            planned.append((source,entry))

        def acquire(item):
            source, entry = item
            try:
                result = fetch(source,entry,args.staged)
                file = args.staged/(source+'.mp4')
                duration = measure(file)
                if duration is None:
                    raise ValueError('Original media tail did not decode')
                return *result, {'video':str(file.resolve()),'duration_s':duration,
                                 'media_verification':'official-zip-crc32-size-tail'}
            except (ValueError,OSError,requests.RequestException,zlib.error) as error:
                return source, str(error)

        results = {}
        with ThreadPoolExecutor(max_workers=4) as pool:
            for job in as_completed([pool.submit(acquire,item) for item in planned]):
                source, status, *verified = job.result()
                results[source] = status
                if verified:
                    for q in manifest:
                        if q['dataset']=='Video-MME' and q['source_id']==source:
                            q.update(verified[0])
                    write_json(args.root/'manifest.json',manifest)
                print(source,status,flush=True)
                log_name = 'last-acquisition.json' if args.fetch_scope=='long-first300' else f'acquisition-{args.fetch_scope}.json'
                write_json(args.root/log_name,{'targeted':[s for s,_ in planned],'outcomes':results})
        print(json.dumps(make_manifest(args.root,args.zip_index,args.local_candidates,args.staged,args.v2_zip_index),ensure_ascii=False),flush=True)


if __name__ == '__main__':
    main()
