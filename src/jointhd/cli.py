"""Command-line interface for reusable long-video evidence packs."""
import argparse
import json
import os
from pathlib import Path
import sys
import time

import av
import httpx

from .index import build
from .address import chapters, load_timeline, occurrences
from .media import identity, write_json
from .packing import split_rows
from .provider import answer
from .reader import build_pack
from .reference import build_reference


def parser():
    p = argparse.ArgumentParser(prog='jointhd',description=__doc__)
    p.add_argument('--cache',type=Path,default=Path(os.environ.get('JOINTHD_CACHE',Path.home()/'.cache'/'jointhd')))
    p.add_argument('--samples',type=int,default=192)
    p.add_argument('--clip',type=Path,default=os.environ.get('JOINTHD_CLIP_ONNX'))
    p.add_argument('--notes',type=Path,help='Optional timestamped SRT or JSON OCR/ASR sidecar')
    p.add_argument('--ocr',action='store_true',help='Read sparse real frames with RapidOCR')
    commands = p.add_subparsers(dest='command',required=True)
    for name in ('index','overview','ask','summarize','inspect'):
        sub = commands.add_parser(name)
        sub.add_argument('video')
        if name=='index':
            continue
        if name=='ask':
            sub.add_argument('question')
        if name=='inspect':
            sub.add_argument('--start',type=float,required=True)
            sub.add_argument('--end',type=float,required=True)
            sub.add_argument('--question',default='Describe the visible evidence in this specific time window.')
        sub.add_argument('--profile',choices=['fast','balanced','quality','research-repro'],default='balanced')
        sub.add_argument('--reference-state',type=Path,help='Frozen paper index and first page prepared from this video')
        sub.add_argument('--reference-checkout',type=Path,default=os.environ.get('JOINTHD_V5'),help='Prepare paper state using a V5 checkout')
        sub.add_argument('--choices-json',default='[]',help='Optional answer choices for the paper profile')
        sub.add_argument('--reference-tier',choices=['fast','balanced','quality'],default='quality')
        sub.add_argument('--expansion',choices=['gain','focused','uniform'],default='gain')
        sub.add_argument('--additions',type=int,choices=[8,16],default=16)
        sub.add_argument('--context',default='',help='Optional earlier conversation context')
        sub.add_argument('--answer',action='store_true',help='Explicitly send the pack to a configured vision API')
        sub.add_argument('--max-tokens',type=int)
        sub.add_argument('--packing',choices=['single','split'],default='single',
                         help='Keep each evidence page intact or send its two row halves')
        sub.add_argument('--output',type=Path,help='Save the JSON result and any provider receipt')
    for name in ('chapters','expand'):
        sub=commands.add_parser(name)
        sub.add_argument('video')
        sub.add_argument('--pack',type=Path,required=True,help='A saved Balanced or Quality evidence JSON')
        sub.add_argument('--output',type=Path)
        if name=='expand':
            sub.add_argument('code')
            sub.add_argument('--occurrence',type=int)
            sub.add_argument('--radius',type=float,default=4.)
        else:
            sub.add_argument('--query',default='',help='Search timestamped OCR and transcript notes')
    return p


def execute(args):
    began = time.perf_counter()
    cache = args.cache.expanduser().resolve()
    if args.command!='inspect' and (getattr(args,'profile',None)=='research-repro' or getattr(args,'reference_state',None)):
        if not args.reference_state:
            if not args.reference_checkout:
                raise ValueError('Use --reference-state or configure a V5 checkout for the research profile')
            from .research_adapter import prepare
            from .reader import PROMPTS
            question=getattr(args,'question',PROMPTS.get(args.command,''))
            args.reference_state=prepare(args.video,question,json.loads(args.choices_json),args.reference_checkout,cache,
                                         summary=args.command=='summarize',context=args.context)
        tier=args.reference_tier if args.profile=='research-repro' else args.profile
        size=args.additions if tier=='quality' else 0
        state_key=identity(args.reference_state)
        result=build_reference(args.video,args.reference_state,cache/'reference'/(state_key),
                               args.expansion,size,tier=tier)
        if getattr(args,'question',result['question'])!=result['question']:
            raise ValueError('This reference state was generated for a different question')
        if args.packing=='split':
            result=split_rows(result,cache)
        if args.answer:
            result['receipt']=answer(result,cache,args.max_tokens or (570 if args.command=='summarize' else 152))
            result['api_calls']=result['receipt']['api_calls']
        result['end_to_end_seconds']=time.perf_counter()-began
        result['reference_state']=str(args.reference_state)
        if args.output:
            write_json(args.output,result)
        return result
    path, root, data, reused, index_s = build(args.video,cache,samples=args.samples,clip=args.clip,notes=args.notes,ocr=args.ocr)
    common = {'media':str(path),'index':str(root/'index.json'),'video_sha256':data['sha256'],
              'duration_s':data['duration_s'],'observations':len(data['observations']),
              'index_reused':reused,'index_seconds':index_s}
    if args.command=='index':
        result = {**common,'api_calls':0}
    elif args.command in ('chapters','expand'):
        trace=load_timeline(args.pack,data['sha256'])
        result={**common,'command':args.command,'api_calls':0}
        if args.command=='chapters':
            result['chapters']=chapters(trace,data['notes'],args.query)
        else:
            found=occurrences(trace,args.code)
            result['occurrences']=found
            if args.occurrence is not None:
                if not 1<=args.occurrence<=len(found) or not 1<=args.radius<=15:
                    raise ValueError('Use a listed occurrence and a radius from 1 to 15 seconds')
                observed=found[args.occurrence-1]
                center=(observed['first_seconds']+observed['last_seconds'])/2
                window=(max(0,center-args.radius),min(data['duration_s'],center+args.radius))
                pack, pack_s=build_pack(path,root,data,'inspect',f'Observed occurrence of {args.code.upper()}',window=window)
                result={**result,**pack,'command':'expand','pack_seconds':pack_s,'expanded':observed}
    else:
        region = (args.start,args.end) if args.command=='inspect' else None
        pack, pack_s = build_pack(path,root,data,args.command,getattr(args,'question',''),args.profile,args.context,region,args.additions)
        if args.packing=='split':
            pack=split_rows(pack,cache)
        result = {**common,**pack,'pack_seconds':pack_s}
        if args.answer:
            result['receipt'] = answer(pack,cache,args.max_tokens or 400)
            result['api_calls'] = result['receipt']['api_calls']
    result['end_to_end_seconds'] = time.perf_counter()-began
    if getattr(args,'output',None):
        write_json(args.output,result)
    return result


def main():
    cli = parser()
    args = cli.parse_args()
    if not 4<=args.samples<=1000:
        cli.error('Use 4 to 1000 sample targets')
    try:
        result = execute(args)
    except (ValueError,OSError,ImportError,av.error.FFmpegError,httpx.HTTPError) as error:
        cli.exit(2,f'jointhd: {error}\n')
    print(json.dumps(result,ensure_ascii=True,indent=2))
    return int(result.get('receipt',{}).get('status','ok')!='ok')
