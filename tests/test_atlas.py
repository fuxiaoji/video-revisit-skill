from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from jointhd.atlas import Sample, choices, render


class AtlasTest(unittest.TestCase):
    def setUp(self):
        self.anchors=[Sample(i * 100 + 50, i * 10 + 5) for i in range(16)]
        self.pool=[Sample(i * 10,i) for i in range(160)]

    def test_more_samples_from_same_actual_pool_in_fixed_groups(self):
        four=choices(self.anchors,self.pool,160.,'extra4')
        sixteen=choices(self.anchors,self.pool,160.,'atlas16')
        dense=choices(self.anchors,self.pool,160.,'atlas64')
        self.assertEqual([len(x) for x in (four,sixteen,dense)],[4,16,64])
        self.assertTrue({c.sample for c in sixteen}<={c.sample for c in dense})
        self.assertFalse({c.sample for c in dense}&set(self.anchors))
        for i,cell in enumerate(dense):
            parent=i//4
            self.assertEqual(cell.anchor,parent+1)
            self.assertEqual((cell.row//2,cell.column//2),(parent//4,parent%4))

    def test_decode_uses_actual_pts_and_leaves_missing_cells_blank(self):
        accurate=self.anchors[0]
        candidates=[Sample(75,7.5),Sample(175,17.5)]
        cells=choices(self.anchors,candidates,160.,'atlas16')
        with TemporaryDirectory() as folder:
            path=Path(folder)/'atlas.jpg'
            decoded={accurate.pts:Image.new('RGB',(107,81),'yellow'),
                     76:Image.new('RGB',(107,81),'green')}
            rows=render('unused',{'time_base':'1/10','origin_pts':0,'duration_s':160.},
                        self.anchors,cells,'atlas16',path,decoded)
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]['pts'],76)
            self.assertEqual(rows[0]['seconds'],7.6)
            self.assertEqual(rows[0]['requested_pts'],75)
            self.assertEqual(rows[0]['frame_id'],'pts:76')
            with Image.open(path) as image:
                self.assertEqual(image.size,(640,400))
