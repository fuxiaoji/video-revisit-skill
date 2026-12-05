"""Generate the paper's evidence pack from frozen, source-addressable inputs."""
from pathlib import Path

import numpy as np

from .media import identity, read_json, write_json
from .progressive import page, sample_jpegs, select_extra, trace


def replace_trace(prompt, old_trace, new_trace):
    assert old_trace and prompt.count(old_trace)==1, 'Expected one frozen trajectory in the prompt'
    if new_trace:
        return prompt.replace(old_trace,new_trace,1)
    return prompt.replace(old_trace+'\n','',1) if old_trace+'\n' in prompt else prompt.replace(old_trace,'',1)


def build_reference(video,state_path,output,method='gain',size=16,verify_source=True,tier='quality'):
    state_path=Path(state_path)
    state=read_json(state_path)
    asset=lambda key: state_path.parent / state[key]
    if verify_source and identity(Path(video))!=state['source_sha256']:
        raise ValueError('Source video differs from the frozen reference state')
    base=asset('base_image')
    if identity(base)!=state['base_sha256']:
        raise ValueError('Frozen base JPEG has changed')
    prompt=(replace_trace(state['prompt'],state['old_trace'],state['short_text']) if tier=='fast' else state['prompt'])
    result={'images':[str(base)],'image_sha256':[state['base_sha256']],
            'prompt':prompt,'question':state['question'],'source':state['source'],
            'profile':'research-repro','source_sha256':state['source_sha256'],'api_calls':0}
    if not size and tier!='fast':
        timeline=Path(output)/'balanced-timeline.json'
        write_json(timeline,state['timeline'])
        result['timeline']=str(timeline)
    if size:
        with np.load(asset('features'),allow_pickle=False) as features:
            updated=select_extra(features['vectors'],features['pts'],state['timeline'],state['ocr'],size,method,
                                 relevance=state.get('focus_relevance',state['relevance']))
        cache=Path(output).parent.parent/'frame-cache'/state['source_sha256']
        pictures=sample_jpegs(video,[r['pts'] for r in updated['added']],cache)
        extension=page(updated['added'],pictures,Path(output)/f'{method}{size}.jpg')
        combined, chosen=trace(updated,state['relevance'],state['short_text'],spread=state.get('summary',False))
        replaced=replace_trace(state['prompt'],state['old_trace'],combined)
        timeline_path=Path(output)/f'{method}{size}-timeline.json'
        write_json(timeline_path,{**updated,'sent_run_indices':chosen})
        result.update(images=[str(base),extension],image_sha256=[state['base_sha256'],identity(Path(extension))],
                      prompt=replaced,timeline=str(timeline_path),method=method,size=size,
                      newly_matched=updated['newly_matched'],matched_before=updated['matched_before'],
                      matched_after=updated['matched_after'],observations=len(updated['observations']),
                      anchors=updated['added'])
    return result
