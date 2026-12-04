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
from .media import write_json
from .provider import answer
from .reader import build_pack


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
        sub.add_argument('--profile',choices=['fast','balanced'],default='balanced')
        sub.add_argument('--context',default='',help='Optional earlier conversation context')
        sub.add_argument('--answer',action='store_true',help='Explicitly send the pack to a configured vision API')
        sub.add_argument('--max-tokens',type=int,default=400)
        sub.add_argument('--output',type=Path,help='Save the JSON result and any provider receipt')
    return p


def execute(args):
    began = time.perf_counter()
    cache = args.cache.expanduser().resolve()
    path, root, data, reused, index_s = build(args.video,cache,samples=args.samples,clip=args.clip,notes=args.notes,ocr=args.ocr)
    common = {'media':str(path),'index':str(root/'index.json'),'video_sha256':data['sha256'],
              'duration_s':data['duration_s'],'observations':len(data['observations']),
              'index_reused':reused,'index_seconds':index_s}
    if args.command=='index':
        result = {**common,'api_calls':0}
    else:
        region = (args.start,args.end) if args.command=='inspect' else None
        pack, pack_s = build_pack(path,root,data,args.command,getattr(args,'question',''),args.profile,args.context,region)
        result = {**common,**pack,'pack_seconds':pack_s}
        if args.answer:
            result['receipt'] = answer(pack,cache,args.max_tokens)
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
