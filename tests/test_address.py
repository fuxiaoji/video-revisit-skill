from pathlib import Path
from tempfile import TemporaryDirectory

from jointhd.address import chapters, occurrences
from jointhd.index import source_digest


def test_visual_recurrence_keeps_separate_windows():
    trace={'duration_s':1500,'dictionary':[{'code':'G01'}],
           'observations':[{'pts':0,'seconds':0,'code':'G01'},{'pts':1000,'seconds':1000,'code':'G01'}],
           'runs':[{'code':'G01','first_pts':0,'last_pts':0,'sample_count':1},
                   {'code':'G01','first_pts':1000,'last_pts':1000,'sample_count':1}]}
    result=occurrences(trace,'g01')
    assert [r['first_seconds'] for r in result]==[0,1000]
    assert [r['last_seconds'] for r in result]==[0,1000]
    assert len(chapters(trace,[],'',900))==2
    assert chapters(trace,[{'start':1000,'end':1001,'text':'sample label'}],'label')[0]['start_seconds']==900


def test_source_digest_is_rebuilt_after_a_file_change():
    with TemporaryDirectory() as work:
        source=Path(work)/'video.mp4'
        cache=Path(work)/'cache'
        source.write_bytes(b'first')
        original=source_digest(source,cache)
        assert source_digest(source,cache)==original
        source.write_bytes(b'changed length')
        assert source_digest(source,cache)!=original
