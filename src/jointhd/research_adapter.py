"""Prepare a fresh paper-profile state with a configured V5 checkout."""
import json
from pathlib import Path
import sys

from .media import identity, write_json


def prepare(video, question, options, checkout, cache, *, summary=False, context=''):
    checkout=Path(checkout).resolve()
    if not (checkout/'run_v5.py').is_file():
        raise ValueError('Reference checkout must contain run_v5.py')
    if not isinstance(options,list) or (options and not 2<=len(options)<=10):
        raise ValueError('Reference options must be empty or contain two to ten choices')
    sys.path.insert(0,str(checkout))
    try:
        import run_v5 as v5
        import media_v5 as media
        import run as legacy
        from independent import base_prompt
    finally:
        sys.path.remove(str(checkout))
    store=Path(cache)/'frozen-v5'
    media.STORE=v5.STORE=store
    legacy.codec.HERE=legacy.v2.HERE=legacy.refine.HERE=store/'v2'
    q=legacy.v2.make_question(Path(video),question,options or ['unused 1','unused 2'])
    q['options']=options
    bank,aux=media.codec.lean_source(q)
    _,packet,notes=legacy.layout(q,bank,aux)
    src=v5.field(q,[r['pts'] for r in bank['anchors']])
    required=[r['pts'] for r in packet['items'] if r.get('pts') is not None and r['kind']=='original anchor']
    src=v5.question_extras(q,src,required)
    boundary=v5.boundary_ocr(q,src['info'])
    timeline,extras,selection=v5.prepare_prompt(q,packet,notes,aux,boundary,src)
    selected=[timeline['runs'][i] for i in selection['D_runs']]
    relevance=[float(any(r['first_pts']<=o['pts']<=r['last_pts'] for r in selected)) for o in timeline['observations']]
    prompt=v5.prompt(q,base_prompt(q,packet,notes),extras['D'])
    if not options:
        instructions=('Express evidence_seconds as elapsed seconds from the video start. '
                      'For example, a clock time of 12:30 is 750 seconds. Include only observed times.')
        if summary:
            instructions+=' Give chronologically ordered chapters. Use MM:SS clock times in the prose.'
        if context:
            instructions+=' Earlier conversation context follows. Verify any claims against the supplied evidence.\n'+context
        prompt=instructions+'\n'+prompt
    short=''
    at=extras['D'].find('Actual timestamped OCR/ASR excerpts:')
    if at>=0:
        short=extras['D'][at:]
    fast_prefix=(legacy.response_rule(q) if options else 'Return JSON with answer, evidence_seconds and reason. Use actual visible observations and timestamps.\n')
    state={'version':1,'source':q['source'],'source_sha256':identity(Path(q['media'])),'question':question,
           'base_image':packet['images'][0],'base_sha256':timeline['image_sha256'],
           'features':timeline['feature_asset'],'timeline':timeline,'ocr':[*aux.get('ocr',[]),*boundary],
           'old_trace':extras['D'],'short_text':short,'prompt':prompt,'fast_prompt':fast_prefix+base_prompt(q,packet,notes),
           'relevance':relevance,'focus_relevance':v5.relevance(q,src,[]).tolist(),'summary':summary}
    path=store/'prepared'/q['id']/'reference-state.json'
    write_json(path,state)
    return path
