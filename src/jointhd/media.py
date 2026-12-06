"""Real presentation timestamps, bounded media caching, and original RGB reads."""
from contextlib import contextmanager
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep
from uuid import uuid4

import av
import httpx
from PIL import Image, ImageDraw, ImageOps


@contextmanager
def publish_file(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(prefix='.',suffix='.tmp',dir=path.parent,delete=False) as stream:
        temp=Path(stream.name)
    try:
        yield temp
        for delay in (0.025, 0.05, 0.1, 0.2, 0.4):
            try:
                temp.replace(path)
                break
            except PermissionError as error:
                if getattr(error, 'winerror', None) not in (5, 32, 33):
                    raise
                sleep(delay)
        else:
            temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def write_json(path, value):
    with publish_file(path) as temp:
        temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def identity(path):
    obj = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b''):
            obj.update(chunk)
    return obj.hexdigest()


def source_path(source, cache, max_bytes=8 * 1024**3):
    if not source.lower().startswith(('http://', 'https://')):
        path = Path(source).expanduser().resolve(strict=True)
        if not path.is_file():
            raise ValueError('The source must be a readable video file')
        return path
    digest = hashlib.sha256(source.encode()).hexdigest()
    path = cache / 'downloads' / f'{digest}.media'
    if path.is_file():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f'{digest}.{uuid4().hex}.part')
    try:
        with httpx.stream('GET', source, follow_redirects=True, timeout=60) as response:
            response.raise_for_status()
            if 'html' in response.headers.get('content-type', '').lower():
                raise ValueError('Use a direct media URL or a local authorized copy')
            received = 0
            with temp.open('wb') as out:
                for chunk in response.iter_bytes(1 << 20):
                    received += len(chunk)
                    if received > max_bytes:
                        raise ValueError('The remote video exceeds the download limit')
                    out.write(chunk)
        with video_stream(temp):
            pass
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return path


@contextmanager
def video_stream(path):
    with av.open(str(path), mode='r') as container:
        if not container.streams.video:
            raise ValueError('The source has no video stream')
        stream = container.streams.video[0]
        stream.thread_count = 2
        yield container, stream


def probe(path):
    with video_stream(path) as (container, stream):
        duration = float(stream.duration * stream.time_base) if stream.duration else (container.duration or 0) / 1e6
        if duration <= 0:
            raise ValueError('The video lacks a usable duration')
        return {'duration_s': duration, 'origin_pts': stream.start_time or 0,
                'time_base': str(stream.time_base), 'width': stream.width, 'height': stream.height}


def seconds(pts, info):
    return float((pts - info['origin_pts']) * Fraction(info['time_base']))


def read_at(path, info, targets, small=False):
    scale = float(Fraction(info['time_base']))
    with video_stream(path) as (container, stream):
        for requested in sorted(set(float(x) for x in targets)):
            target = info['origin_pts'] + round(requested / scale)
            container.seek(target, stream=stream, any_frame=False, backward=True)
            last = None
            for frame in container.decode(stream):
                if frame.pts is None:
                    continue
                if frame.pts >= target:
                    if last is not None and target - last.pts < frame.pts - target:
                        frame = last
                    break
                last = frame
            else:
                frame = last
            if frame is None or frame.pts is None:
                continue
            if small:
                w,h = frame.width,frame.height
                ratio = min(1, 336/max(w,h))
                frame = frame.reformat(width=max(2,int(w*ratio)), height=max(2,int(h*ratio)), format='rgb24')
            yield int(frame.pts), frame.to_image()


def contact_page(items, path):
    image = Image.new('RGB', (1280,800), (19,24,32))
    draw = ImageDraw.Draw(image)
    for i, (frame, label, box) in enumerate(items):
        x,y = i%4*320, i//4*200
        fit = ImageOps.contain(frame.convert('RGB'), (316,176))
        image.paste(fit, (x+(320-fit.width)//2, y+(180-fit.height)//2))
        if box:
            a,b,c,d=box
            left,top=x+(320-fit.width)//2,y+(180-fit.height)//2
            draw.rectangle((left+a*fit.width,top+b*fit.height,left+c*fit.width,top+d*fit.height),
                           outline=(255,197,70),width=3)
        draw.text((x+6,y+182), label, fill=(247,248,250))
    with publish_file(path) as temp:
        image.save(temp, format='JPEG', quality=90, optimize=True)
