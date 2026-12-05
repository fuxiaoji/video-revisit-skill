from pathlib import Path

from PIL import Image

from jointhd.media import identity
from jointhd.packing import split_rows


def test_split_preserves_page_order_and_references(tmp_path):
    path = tmp_path / 'page.jpg'
    canvas = Image.new('RGB', (1280, 800), 'red')
    canvas.paste('blue', (0, 400, 1280, 800))
    canvas.save(path)
    packet = {'images': [str(path)], 'prompt': 'Inspect G04 at 15.0s.', 'timeline': 'timeline.json'}

    split = split_rows(packet, tmp_path)

    assert split['timeline'] == packet['timeline']
    assert split['full_pages'] == packet['images']
    assert split['full_page_sha256'] == [identity(path)]
    assert split['image_sha256'] == [identity(Path(part)) for part in split['images']]
    assert split['prompt'].endswith(packet['prompt'])
    for half, color in zip(split['images'], [0, 2], strict=True):
        with Image.open(half) as image:
            assert image.size == (1280, 400)
            assert image.getpixel((640, 200))[color] >= 250
    assert split_rows(packet, tmp_path)['images'] == split['images']
    assert all(Path(path).is_file() for path in split['images'])


def test_split_keeps_atlas_before_appended_source_page(tmp_path):
    overview = tmp_path / 'overview.jpg'
    atlas = tmp_path / 'atlas.jpg'
    source = tmp_path / 'source.jpg'
    for path, size, color in [(overview, (1280, 800), 'red'), (atlas, (640, 400), 'white'),
                              (source, (1280, 800), 'blue')]:
        Image.new('RGB', size, color).save(path)
    pack = {'images': [str(overview), str(atlas), str(source)], 'atlas': {'cells': []},
            'prompt': 'Open the source comparison.'}
    split = split_rows(pack, tmp_path)
    assert len(split['images']) == 5
    assert split['images'][2] == str(atlas)
    assert split['full_page_sha256'] == [identity(overview), identity(atlas), identity(source)]
    assert 'original sequence position' in split['prompt']
