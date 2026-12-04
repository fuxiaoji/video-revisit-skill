import numpy as np

from jointhd.timeline import compact_trajectory, encode_runs


def test_full_video_trace_spans_late_quarter():
    times = list(range(0,800,20))
    codes = ['G01' if i%2==0 else 'G02' for i,_ in enumerate(times)]
    runs, gaps = encode_runs(times,codes,22)
    data = {'duration_s':800,'dictionary':[{'code':'G01','slot':1},{'code':'G02','slot':2}],
            'observations':[{'pts':t,'seconds':t,'code':c} for t,c in zip(times,codes)],
            'runs':runs,'gaps':gaps}
    _, selection = compact_trajectory(data,np.zeros(len(times)),145,short=True,spread=True)
    pts = [runs[i]['first_pts'] for i in selection]
    assert min(pts)<200 and max(pts)>=600
