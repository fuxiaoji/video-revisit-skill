"""Cache observable full-video samples without asking an answer model."""
from functools import lru_cache
import hashlib
import math
import re
import time

import numpy as np

from .media import identity, probe, read_at, read_json, seconds, source_path, write_json
from .timeline import normalize


def light_embedding(image):
    small = np.asarray(image.convert('RGB').resize((8,8)), dtype=np.float32)/255
    spatial = (small - small.mean((0,1), keepdims=True)).ravel()
    histogram = np.concatenate([np.histogram(small[:,:,i], bins=8, range=(0,1))[0] for i in range(3)])/64
    return normalize(np.r_[spatial, 2*histogram])


@lru_cache(maxsize=2)
def clip_session(path):
    import onnxruntime as ort
    settings = ort.SessionOptions()
    settings.intra_op_num_threads = 2
    settings.inter_op_num_threads = 1
    return ort.InferenceSession(str(path), sess_options=settings, providers=['CPUExecutionProvider'])


def clip_embeddings(images, path):
    session = clip_session(path)
    chunks = []
    for i in range(0, len(images), 12):
        batch = np.stack([np.asarray(x.resize((224,224)),dtype=np.float32)/255 for x in images[i:i+12]])
        batch = (batch - np.float32([.48145466,.4578275,.40821073])) / np.float32([.26862954,.26130258,.27577711])
        chunks.extend(normalize(session.run(['image_embeds'], {'pixel_values':batch.transpose(0,3,1,2)})[0]))
    return chunks


def parse_clock(value):
    parts = value.replace(',','.').split(':')
    return sum(float(unit) * 60**position for position, unit in enumerate(reversed(parts)))


def read_notes(notes_path, source):
    candidate = notes_path or source.with_suffix('.srt')
    if not candidate.is_file():
        if notes_path:
            raise FileNotFoundError(candidate)
        return None, []
    if candidate.suffix.lower() == '.json':
        rows = read_json(candidate)
    else:
        data = candidate.read_text(encoding='utf-8-sig').replace('\r\n','\n')
        rows = []
        for block in re.split(r'\n\s*\n',data):
            clock = r'(?:\d+:)?\d+:\d+[,.]\d+'
            match = re.search(rf'({clock})[ \t]+-->[ \t]+({clock})[^\n]*\n(.+)',block,re.S)
            if match:
                rows.append({'start':parse_clock(match[1]),'end':parse_clock(match[2]),
                             'kind':'subtitle','text':re.sub(r'<[^>]+>','',match[3])})
    out = []
    for r in rows:
        start,end = float(r['start']),float(r.get('end',r['start']))
        text = ' '.join(str(r['text']).split())[:500]
        if math.isfinite(start) and math.isfinite(end) and 0 <= start <= end and text:
            out.append({'start':start,'end':end,'kind':str(r.get('kind','provided'))[:20],'text':text})
    return identity(candidate), sorted(out,key=lambda r:r['start'])


def build(video, cache, *, samples=192, clip=None, notes=None, ocr=False):
    started = time.perf_counter()
    path = source_path(video,cache)
    digest = source_digest(path,cache)
    notes_digest, texts = read_notes(notes, path)
    signature = hashlib.sha256(repr((samples, identity(clip) if clip else None, notes_digest, ocr)).encode()).hexdigest()[:20]
    root = cache/'videos'/digest/signature
    dest = root/'index.json'
    if dest.is_file():
        return path, root, read_json(dest), True, time.perf_counter()-started
    info = probe(path)
    step = max(1., info['duration_s']/samples)
    targets = np.arange(0, info['duration_s'], step)
    selected = dict(read_at(path,info,targets,small=True))
    if not selected:
        raise ValueError('No frames with presentation timestamps could be sampled')
    pts = sorted(selected)
    images = [selected[p] for p in pts]
    features = clip_embeddings(images,clip) if clip else [light_embedding(image) for image in images]
    if ocr:
        from rapidocr_onnxruntime import RapidOCR
        reader = RapidOCR()
        positions = sorted({0,1,len(pts)-1,*map(int,np.linspace(0,len(pts)-1,18))} & set(range(len(pts))))
        for i in positions:
            detections, _ = reader(np.asarray(images[i])[:,:,::-1].copy())
            words = ' '.join(x[1] for x in (detections or []) if x[2] >= .65)
            if words:
                t = max(0.,seconds(pts[i],info))
                texts.append({'kind':'ocr','start':t,'end':t,'text':words[:300]})
    rows = [{'pts':p,'seconds':seconds(p,info),'feature':f.tolist()} for p,f in zip(pts,features)]
    metadata = {**info,'sha256':digest,'repr':'clip' if clip else 'light',
                'sample_step_s':step,'observations':rows,'notes':sorted(texts,key=lambda r:r['start'])}
    write_json(dest,metadata)
    return path, root, metadata, False, time.perf_counter()-started


def source_digest(path, cache):
    """Reuse a verified content digest for an unchanged local file."""
    def stamp():
        stat=path.stat()
        return [stat.st_dev,stat.st_ino,stat.st_size,stat.st_mtime_ns,stat.st_ctime_ns]

    key=hashlib.sha256(str(path.absolute()).encode()).hexdigest()
    receipt=cache/'source-digests'/f'{key}.json'
    before=stamp()
    if receipt.is_file():
        saved=read_json(receipt)
        if saved['stat']==before:
            return saved['sha256']
    digest=identity(path)
    if stamp()!=before:
        raise ValueError('The video changed while its content was checked')
    write_json(receipt,{'stat':before,'sha256':digest})
    return digest
