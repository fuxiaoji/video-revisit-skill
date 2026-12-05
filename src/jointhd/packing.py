"""Provider-independent transport for an already generated evidence page."""
from pathlib import Path

from PIL import Image

from .media import identity, publish_file
from .provider import make_prompt


LEGEND = (
    'Each 4×4 page is sent as two images. The first image of each pair contains '
    'rows 1–2 and the second contains rows 3–4. The original page and cell numbers are unchanged.'
)


def split_rows(pack, cache):
    """Keep the evidence and row-major order while halving the height of each image."""
    images = []
    digests = []
    original_digests = []
    for original in map(Path, pack['images']):
        fingerprint = identity(original)
        original_digests.append(fingerprint)
        directory = cache / 'packing' / fingerprint
        with Image.open(original) as picture:
            if picture.size==(640,400) and pack.get('atlas'):
                images.append(str(original))
                digests.append(fingerprint)
                continue
            if picture.size != (1280, 800):
                raise ValueError('Split packing requires 1280×800 evidence pages')
            for label, top in (('upper', 0), ('lower', 400)):
                part = directory / f'{label}.jpg'
                if not part.is_file():
                    with publish_file(part) as temp:
                        picture.crop((0, top, 1280, top + 400)).save(temp, 'JPEG', quality=98, subsampling=0)
                images.append(str(part))
                digests.append(identity(part))
    legend = LEGEND + (' The compact atlas stays intact in its original sequence position.' if pack.get('atlas') else '')
    result = {**pack, 'images': images, 'image_sha256': digests, 'full_pages': pack['images'],
              'full_page_sha256': original_digests, 'packing': 'split',
              'prompt': legend + '\n' + make_prompt(pack)}
    if 'text' in pack:
        result['text'] = legend + '\n' + pack['text']
    return result
