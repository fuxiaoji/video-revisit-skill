import numpy as np

from jointhd.progressive import select_extra


def test_extension_preserves_observed_codes_and_rejects_ocr_conflict():
    pts=np.array([0,6,12,18])
    vec=np.array([[1,0],[0,1],[0,1],[0,1]],dtype=float)
    obs=[{'pts':int(p),'seconds':float(p),'code':code} for p,code in zip(pts,['G01','?','?','?'])]
    data={'observations':obs,'dictionary':[{'code':'G01','pts':0,'slot':1}],'time_base':'1',
          'threshold':.85,'duration_s':20,'sample_step_s':6}
    reads=[{'pts':6,'confidence':.99,'text':'red word today'},
           {'pts':12,'confidence':.99,'text':'red word today'},
           {'pts':18,'confidence':.99,'text':'blue label yesterday'}]
    result=select_extra(vec,pts,data,reads,1,'gain',balanced=False)
    assert [r['code'] for r in result['observations']]==['G01','G02','G02','?']
    assert result['added'][0]['pts']==6
    assert result['matched_before']==1 and result['matched_after']==3
