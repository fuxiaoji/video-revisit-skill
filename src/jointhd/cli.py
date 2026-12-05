"""Command-line interface for reusable long-video evidence packs."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import sys
import time

import av
import httpx

from .index import build
from .address import atlas_occurrence, chapters, load_atlas, load_timeline, occurrences
from .atlas import MODES
from .media import contact_page, identity, publish_file, read_at, read_json, seconds, write_json
from .packing import split_rows
from .provider import answer
from .reader import build_pack
from .reference import build_reference
from .workflows import find_evidence, lecture_notes, original_points


def clock_seconds(value):
    if ':' in value:
        if not re.fullmatch(r'(?:\d+:)?\d+:[0-5]\d(?:\.\d+)?',value):
            raise argparse.ArgumentTypeError('Use seconds, MM:SS, or HH:MM:SS')
        fields=[float(part) for part in value.split(':')]
        if len(fields)==3 and fields[1]>=60:
            raise argparse.ArgumentTypeError('Minutes must be below 60 when hours are given')
        seconds_value=sum(part*60**i for i,part in enumerate(reversed(fields)))
    else:
        try:
            seconds_value=float(value)
        except ValueError:
            raise argparse.ArgumentTypeError('Use seconds, MM:SS, or HH:MM:SS') from None
    if not math.isfinite(seconds_value) or seconds_value<0:
        raise argparse.ArgumentTypeError('Time must be finite and nonnegative')
    return seconds_value


def parser():
    p = argparse.ArgumentParser(prog='jointhd',description=__doc__)
    p.add_argument('--cache',type=Path,default=Path(os.environ.get('JOINTHD_CACHE',Path.home()/'.cache'/'jointhd')))
    p.add_argument('--samples',type=int,default=192)
    p.add_argument('--clip',type=Path,default=os.environ.get('JOINTHD_CLIP_ONNX'))
    p.add_argument('--notes',type=Path,help='Optional timestamped SRT or JSON OCR/ASR sidecar')
    p.add_argument('--ocr',action='store_true',help='Read sparse real frames with RapidOCR')
    commands = p.add_subparsers(dest='command',required=True)
    for name in ('index','overview','ask','summarize','inspect','lecture-notes','find-evidence','study'):
        sub = commands.add_parser(name)
        sub.add_argument('video')
        if name=='index':
            continue
        if name in ('ask','find-evidence'):
            sub.add_argument('question')
        if name=='study':
            sub.add_argument('--state',type=Path,required=True,help='Save and reuse a local session JSON')
            sub.add_argument('--task',choices=('overview','chapter','find','compare','detail','evidence'),default='overview')
            sub.add_argument('--question',default='')
            sub.add_argument('--start',type=clock_seconds)
            sub.add_argument('--end',type=clock_seconds)
        if name=='inspect':
            sub.add_argument('--start',type=clock_seconds,required=True,help='Seconds or a clock time')
            sub.add_argument('--end',type=clock_seconds,required=True,help='Seconds or a clock time')
            sub.add_argument('--question',default='Describe the visible evidence in this specific time window.')
        sub.add_argument('--profile',choices=['fast','balanced','atlas','quality','research-repro',*MODES],default='atlas16' if name in ('lecture-notes','find-evidence','study') else 'balanced')
        sub.add_argument('--reference-state',type=Path,help='Frozen paper index and first page prepared from this video')
        sub.add_argument('--reference-checkout',type=Path,default=os.environ.get('JOINTHD_V5'),help='Prepare paper state using a V5 checkout')
        sub.add_argument('--choices-json',default='[]',help='Optional answer choices for the paper profile')
        sub.add_argument('--reference-tier',choices=['fast','balanced','quality',*MODES],default='quality')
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
        sub.add_argument('--pack',type=Path,required=True,help='A saved JointHD evidence JSON with time addresses')
        sub.add_argument('--output',type=Path)
        if name=='expand':
            sub.add_argument('code')
            selection=sub.add_mutually_exclusive_group()
            selection.add_argument('--occurrence',type=int)
            selection.add_argument('--compare',action='store_true',help='Read the earliest and latest observed match')
            sub.add_argument('--radius',type=float,default=4.)
        else:
            sub.add_argument('--query',default='',help='Search timestamped OCR and transcript notes')
    return p


def compare_occurrences(path, root, info, code, found):
    if not found or found[0]['first_pts']==found[-1]['last_pts']:
        raise ValueError('Choose a dictionary code with at least two observed matches')
    selected=(found[0],found[-1])
    directory=root/'comparisons'/f"{code.upper()}-{selected[0]['first_pts']}-{selected[-1]['last_pts']}"
    receipt=directory/'comparison.json'
    if receipt.is_file():
        cached=read_json(receipt)
        if all(Path(path).is_file() for path in [*cached['images'],*(r['original'] for r in cached['evidence'])]):
            return cached
    directory.mkdir(parents=True,exist_ok=True)
    targets=[selected[0]['first_seconds'],selected[-1]['last_seconds']]
    decoded=dict(read_at(path,info,targets))
    if len(decoded)<2:
        raise ValueError('Could not decode one distinct frame at each requested occurrence')
    evidence=[]
    for i,(pts, image) in enumerate(sorted(decoded.items()),1):
        dest=directory/f'original-{i}.png'
        with publish_file(dest) as temp:
            image.save(temp,'PNG')
        evidence.append({'pts':pts,'seconds':seconds(pts,info),'frame_id':f'pts:{pts}','original':str(dest),
                         'width':image.width,'height':image.height})
    page=directory/'compare.jpg'
    contact_page([(image,f"{item['seconds']:.3f}s",None)
                  for item, image in zip(evidence,[decoded[p] for p in sorted(decoded)])],page)
    result={'images':[str(page)],'evidence':evidence,'compared':list(selected),
            'text':'Compare the two real observations and describe their visible differences.'}
    write_json(receipt,result)
    return result


def study_pack(args, path, root, info):
    state = read_json(args.state) if args.state.is_file() else {
        'video_sha256': info['sha256'], 'turns': []
    }
    if state.get('video_sha256') != info['sha256']:
        raise ValueError('Open a new study state for another video')
    notes = [args.context] if args.context else []
    for turn in state['turns'][-5:]:
        if turn.get('answer'):
            notes.append(f"Earlier task ({turn['task']}): {turn['answer'][:850]}")
    context = '\n'.join(notes)
    if args.task == 'overview':
        pack = lecture_notes(path, root, info, args.profile, context)
    elif args.task == 'find':
        pack = find_evidence(path, root, info, args.question, args.profile, context)
    elif args.task == 'compare':
        if args.start is None or args.end is None or args.start >= args.end:
            raise ValueError('Compare requires two increasing original times')
        pack = original_points(path, root, info, [args.start, args.end])
        pack.update(text='Compare the two real original observations. Report visible changes.',
                    question=args.question or 'What changed between these two observations?',
                    context=context, profile='original', api_calls=0)
    else:
        if args.start is None or args.end is None:
            raise ValueError('Use --start and --end for a chapter or source window')
        prompts = {'chapter':'Summarize this chapter and cite at least two visible facts.',
                   'detail':'Describe the visible details in this window.',
                   'evidence':'Return the timestamped original observations.'}
        pack, _ = build_pack(path, root, info, 'inspect', args.question or prompts[args.task],
                             'fast', context, (args.start, args.end))
    pack.update(command='study', study_task=args.task, study_state=str(args.state))
    return pack, state


def execute(args):
    began = time.perf_counter()
    cache = args.cache.expanduser().resolve()
    if getattr(args,'profile',None)=='atlas':
        args.profile='atlas16'
    if getattr(args,'profile',None)=='research-repro' and args.reference_tier in MODES:
        if args.reference_state:
            raise ValueError('The atlas research tiers use the shared source index directly')
        args.profile=args.reference_tier
    workflow = args.command in ('lecture-notes', 'find-evidence', 'study')
    if workflow and (args.profile == 'research-repro' or args.reference_state):
        raise ValueError('Use a portable evidence profile for this workflow')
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
        result={**common,'command':args.command,'api_calls':0}
        supplied=read_json(args.pack)
        if args.command=='chapters':
            if supplied.get('atlas'):
                atlas=load_atlas(args.pack,data['sha256'])
                trace={**atlas,'observations':sorted([*atlas['anchors'],*atlas['observations']],key=lambda r:r['pts'])}
            else:
                trace=load_timeline(args.pack,data['sha256'])
            result['chapters']=chapters(trace,data['notes'],args.query)
        else:
            if supplied.get('atlas'):
                found=atlas_occurrence(args.pack,data['sha256'],args.code)
            else:
                found=occurrences(load_timeline(args.pack,data['sha256']),args.code)
            result['occurrences']=found
            if args.compare:
                result.update(compare_occurrences(path,root,data,args.code,found))
            elif args.occurrence is not None:
                if not 1<=args.occurrence<=len(found) or not 1<=args.radius<=15:
                    raise ValueError('Use a listed occurrence and a radius from 1 to 15 seconds')
                observed=found[args.occurrence-1]
                center=(observed['first_seconds']+observed['last_seconds'])/2
                window=(max(0,center-args.radius),min(data['duration_s'],center+args.radius))
                pack, pack_s=build_pack(path,root,data,'inspect',f'Observed occurrence of {args.code.upper()}',window=window)
                result={**result,**pack,'command':'expand','pack_seconds':pack_s,'expanded':observed}
    elif workflow:
        started = time.perf_counter()
        if args.command == 'lecture-notes':
            pack = lecture_notes(path, root, data, args.profile, args.context)
        elif args.command == 'find-evidence':
            pack = find_evidence(path, root, data, args.question, args.profile, args.context)
        else:
            pack, state = study_pack(args, path, root, data)
        if args.packing == 'split':
            pack = split_rows(pack, cache)
        result = {**common, **pack, 'pack_seconds':time.perf_counter() - started}
        if args.answer and not (args.command == 'study' and args.task == 'evidence'):
            result['receipt'] = answer(pack, cache, args.max_tokens or 560)
            result['api_calls'] = result['receipt']['api_calls']
        if args.command == 'study':
            receipt = result.get('receipt', {})
            state['turns'].append({'task':args.task, 'question':pack['question'],
                                   'answer':receipt.get('answer'), 'usage':receipt.get('usage'),
                                   'status':receipt.get('status', 'local'), 'evidence':pack.get('evidence', [])})
            write_json(args.state, state)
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
