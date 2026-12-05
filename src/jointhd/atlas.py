"""Choose and render source-addressable observations between sixteen fixed anchors."""
from bisect import bisect_right
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageOps

from .media import publish_file, read_at, seconds
from .timeline import stamp


MODES = {'extra4': 2, 'atlas16': 4, 'atlas64': 8}
LEGEND = (
    'The second image contains additional sampled original frames at their displayed times. '
    'Each T label addresses one sampled original frame. Empty cells have no observation.'
)


@dataclass(frozen=True)
class Sample:
    pts: int
    seconds: float


@dataclass(frozen=True)
class Cell:
    code: str
    row: int
    column: int
    anchor: int | None
    sample: Sample


def fill(pool, limits, count):
    """Split the largest available time gaps, breaking ties by earlier observations."""
    remaining = list(pool)
    selected = []
    for _ in range(min(len(remaining), count)):
        chosen = max(remaining, key=lambda item: (
            min(abs(item.seconds - old) for old in limits), -item.seconds, -item.pts))
        remaining.remove(chosen)
        limits = [*limits, chosen.seconds]
        selected.append(chosen)
    return selected


def choices(anchors, candidates, duration, mode):
    if len(anchors) != 16 or any(a.seconds >= b.seconds for a, b in zip(anchors, anchors[1:])):
        raise ValueError('A time atlas requires sixteen distinct anchors in chronological order')
    fixed = {item.pts for item in anchors}
    pool = [s for s in sorted(set(candidates), key=lambda v: (v.seconds, v.pts))
            if s.pts not in fixed and 0. <= s.seconds <= duration]
    if mode == 'extra4':
        picked = sorted(fill(pool, [0., duration, *(s.seconds for s in anchors)], 4),
                        key=lambda s: s.seconds)
        return [Cell(f'T{i+1:02d}', i//2, i%2, None, s) for i, s in enumerate(picked)]
    if mode not in ('atlas16','atlas64'):
        raise ValueError('Unknown time-atlas mode')
    edges = [0., *((a.seconds+b.seconds)/2 for a,b in zip(anchors, anchors[1:])), duration]
    by_anchor = [[] for _ in anchors]
    for sample in pool:
        by_anchor[min(15, bisect_right(edges, sample.seconds)-1)].append(sample)
    out = []
    for i, (anchor, group) in enumerate(zip(anchors, by_anchor)):
        count = 1 if mode == 'atlas16' else 4
        picked = sorted(fill(group, [edges[i], anchor.seconds, edges[i+1]], count), key=lambda s: s.seconds)
        for j, sample in enumerate(picked):
            column, row = i%4, i//4
            suffix = ''
            if count == 4:
                column, row = 2*column+j%2, 2*row+j//2
                suffix = chr(ord('a')+j)
            out.append(Cell(f'T{i+1:02d}{suffix}', row, column, i+1, sample))
    return out


def observe(path, info, requested):
    return dict(read_at(path,info,[s.seconds for s in requested],small=True))


def render(path, info, anchors, cells, mode, output, decoded=None):
    if decoded is None:
        decoded = observe(path,info,[cell.sample for cell in cells])
    canvas = Image.new('RGB',(640,400),(16,20,26))
    draw = ImageDraw.Draw(canvas)
    grid = MODES[mode]
    width, height = 640//grid, 400//grid
    group = 2 if mode=='atlas64' else 1
    for i in range(0,grid,group):
        for j in range(0,grid,group):
            draw.rectangle((i*width,j*height,(i+group)*width-1,(j+group)*height-1),
                           outline=(75,88,99))
    actual = {pts:seconds(pts,info) for pts in decoded}
    fixed = {s.pts for s in anchors}
    used = set()
    manifest = []
    for cell in cells:
        requested = cell.sample
        pts = requested.pts
        if pts not in actual:
            pts = min(actual, key=lambda p: abs(actual[p]-requested.seconds), default=None)
        if pts is None or pts in fixed or pts in used or abs(actual[pts]-requested.seconds)>1.:
            continue
        if cell.anchor is not None:
            i = cell.anchor-1
            start = (anchors[i-1].seconds+anchors[i].seconds)/2 if i else 0.
            end = (anchors[i].seconds+anchors[i+1].seconds)/2 if i<15 else info['duration_s']
            if not start<=actual[pts]<=end:
                continue
        used.add(pts)
        frame = ImageOps.contain(decoded[pts].convert('RGB'),(width-4,height-14))
        x, y = cell.column*width, cell.row*height
        canvas.paste(frame,(x+(width-frame.width)//2,y+1+(height-12-frame.height)//2))
        draw.text((x+3,y+height-12),f'{cell.code} {stamp(actual[pts])}',fill=(246,249,252))
        manifest.append({'code':cell.code,'page':2,'row':cell.row+1,'column':cell.column+1,
                         'anchor_slot':cell.anchor,'pts':pts,'seconds':actual[pts],
                         'frame_id':f'pts:{pts}','requested_pts':requested.pts,
                         'requested_seconds':requested.seconds})
    with publish_file(output) as temp:
        canvas.save(temp, 'JPEG', quality=90, subsampling=0)
    return manifest
