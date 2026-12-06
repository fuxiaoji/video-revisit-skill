"""Portable public-benchmark mode for run_panel.py."""
import argparse
from collections import defaultdict
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from getpass import getpass
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore, Lock
from time import perf_counter, sleep

from PIL import Image

from jointhd import provider
from jointhd.choices import parse_choice as parse_answer
from jointhd.index import build
from jointhd.media import contact_page, read_at, read_json, seconds, write_json
from jointhd.progressive import uniform_indices
from jointhd.reader import build_pack


ARMS = ('uniform16','atlas16','uniform32','upstream')
PRICES = {'glm-5.3-flash':(.8,.23,2.8), 'glm-5.4':(8,2,28)}
PROTOCOL = 'portable-atlas16-visual-v1'
WIDE = 'The first image contains sixteen chronological wide-field observations.'
MAX_OUTPUT = 1024
SYSTEM = ('Use the sampled video observations to select the best answer. Observations are discrete. '
          'Reply with only the option letter, without an explanation.')


def checksum(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def packet_for(media, cache, wanted, upstream):
    path, root, info, reused, index_time = build(media,cache,samples=192)
    base = root/'atlas-v1'
    began = perf_counter()
    packets = {}
    if {'uniform16','atlas16'} & set(wanted):
        atlas, _ = build_pack(path,root,info,'overview',profile='atlas16')
        packets['atlas16'] = (atlas['images'], atlas['text'], atlas['atlas'])
        packets['uniform16'] = (atlas['images'][:1], WIDE, str(base/'u16.json'))
    if 'uniform32' in wanted:
        source = base/'uniform32.json'
        if not source.is_file():
            available = info['observations']
            ids = sorted(uniform_indices([s['seconds'] for s in available],list(range(len(available))),32,info['duration_s']))
            samples = [available[i] for i in ids]
            if len(samples) != 32:
                raise ValueError('Uniform 32 needs 32 distinct sampled observations')
            decoded = dict(read_at(path,info,[r['seconds'] for r in samples],small=True))
            pages, observations = [], []
            for start in (0,16):
                image = base/f'u32-{start//16+1}.jpg'
                cells = []
                for slot, item in enumerate(samples[start:start+16],start+1):
                    pts = item['pts']
                    if pts not in decoded:
                        raise ValueError('An indexed Uniform 32 observation could not be read')
                    label = f'G{slot:02d}'
                    observations.append({'pts':pts,'seconds':item['seconds'],'slot':slot,'code':label})
                    cells.append((decoded[pts],f'{label} {item["seconds"]:.2f}s',None))
                contact_page(cells,image)
                pages.append(image.name)
            write_json(source,{'images':pages,'observations':observations})
        saved = read_json(source)
        packets['uniform32'] = ([str(base/name) for name in saved['images']],
                                'The two images contain thirty-two chronological wide-field observations.',str(source))
    if 'upstream' in wanted:
        if not upstream:
            raise ValueError('Supply the actual upstream understand.py with --upstream-script')
        upstream_material(path,base,Path(upstream),info)
        source = base/'upstream.json'
        saved = read_json(source)
        packets['upstream'] = ([str(base/name) for name in saved['images']],
                               'The images contain chronological observations sampled by video-understander.',
                               str(source))
    return packets, {'index_reused':reused,'index_s':index_time,'page_s':perf_counter()-began,
                     'source_sha256':info['sha256'],'duration_s':info['duration_s']}


def upstream_material(path, root, script, info):
    """Run the upstream balanced sampler with visual-only settings, then pack its actual frames."""
    marker = root/'upstream.json'
    script_hash = checksum(script)
    if marker.is_file() and read_json(marker).get('upstream_entry_sha256') == script_hash:
        return
    root.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='upstream-',dir=root) as temp:
        cmd = [os.sys.executable,str(script.resolve()),str(path),'--detail','balanced','--no-asr',
               '--resolution','336','--no-keep-video','--output-dir',temp]
        out = subprocess.run(cmd,check=False,capture_output=True,text=True,encoding='utf-8',timeout=1200)
        if out.returncode:
            raise RuntimeError(f'Upstream extraction exited {out.returncode}: {out.stderr[-400:]}')
        doc = json.loads(out.stdout)
        observations = read_json(Path(doc['frames_index_path']))
        if not observations:
            raise ValueError('Upstream did not return evidence frames')
        images = []
        for offset in range(0,len(observations),16):
            chunk = observations[offset:offset+16]
            cells = []
            for row in chunk:
                with Image.open(Path(doc['output_dir'])/row['path']) as frame:
                    cells.append((frame.convert('RGB'),f'{row["timestamp_seconds"]:.2f}s',None))
            name = f'upstream-{offset//16+1:02d}.jpg'
            contact_page(cells,root/name)
            images.append(name)
        write_json(marker,{'images':images,'observations':[{'seconds':row['timestamp_seconds']} for row in observations],
                           'duration_s':info['duration_s'],'upstream_entry_sha256':script_hash,
                           'parameters':['balanced','resolution=336','no-asr']})


def prompt_for(q, legend):
    letters = '\n'.join(f'{chr(65+i)}. {option}' for i,option in enumerate(q['options']))
    return f'{SYSTEM}\n\n{legend}\n\n{q["question"]}\n{letters}'


def parse_strict_answer(text, count):
    lines = [line.strip() for line in text.splitlines() if line.strip()] if isinstance(text,str) else []
    matched = re.fullmatch(r'(?i)(?:Final\s+Answer\s*:\s*|Answer\s*:\s*)?(?:\*\*)?([A-H])(?:\*\*)?\.?',lines[-1]) if lines else None
    return matched[1].upper() if matched and ord(matched[1].upper())-65 < count else ''


def cost_and_usage(model, usage, rates=PRICES):
    prompt = usage.get('prompt_tokens')
    completion = usage.get('completion_tokens')
    hits = usage.get('prompt_cache_hit_tokens',(usage.get('prompt_tokens_details') or {}).get('cached_tokens'))
    reasoning = (usage.get('completion_tokens_details') or {}).get('reasoning_tokens',usage.get('reasoning_tokens'))
    fresh, cached, output = rates[model]
    if prompt is None or completion is None:
        tariff = None
    else:
        charge_hits = min(max(hits or 0,0),prompt)
        tariff = ((prompt-charge_hits)*fresh + charge_hits*cached + completion*output)/1e6
    return {'input_tokens':prompt,'output_tokens':completion,'cached_tokens':hits,
            'reasoning_tokens':reasoning,'tariff_cny':tariff}


def reserve_cost(model, payload, rates=PRICES):
    input_rate, _, output_rate = rates[model]
    tokens = len(payload['prompt'].encode('utf-8')) + 64
    for image in payload['images']:
        with Image.open(image) as pic:
            width, height = pic.size
        tokens += max(2048, ((width+15)//16)*((height+15)//16))
    return (tokens*input_rate + MAX_OUTPUT*output_rate)/1e6


class Ledger:
    def __init__(self, root, limit, per_model=1, rates=PRICES, reconciled=()):
        self.root = root
        self.lock = Lock()
        self.packet_lock = Lock()
        self.limit = limit
        self.rates = rates
        self.model_slots = {model:BoundedSemaphore(per_model) for model in rates}
        self.settled = 0.
        self.holds = {}
        self.reconciled = frozenset(reconciled)
        self.blocked_models = set()
        self.transient_failures = 0
        self.stopped = False
        for path in root.glob('charges/*.json'):
            row = read_json(path)
            if row['charged_cny'] is not None:
                self.settled += row['charged_cny']
            elif path.stem not in self.reconciled:
                self.holds[path.stem] = row['reserve_cny']

    def claim(self, key, model, hold):
        with self.lock:
            if self.stopped or model in self.blocked_models:
                return False
            if key in self.holds or key in self.reconciled or self.settled + sum(self.holds.values()) + hold > self.limit + 1e-10:
                return False
            write_json(self.root/'charges'/f'{key}.json',{'model':model,'reserve_cny':hold,'charged_cny':None})
            self.holds[key] = hold
            return True

    def settle(self, model, result, amount):
        key = result['receipt_key']
        with self.lock:
            status = result['status']
            if status in {'http_401','http_402','http_403'}:
                self.stopped = True
            if status == 'http_429' and str(result.get('provider_code')) != '1302':
                self.blocked_models.add(model)
            if status == 'not_sent' or status.startswith('http_4'):
                amount = 0.
            if not result.get('cache_hit') and result.get('api_calls'):
                if status in {'not_sent','unconfirmed'} or status.startswith('http_5'):
                    self.transient_failures += 1
                    if self.transient_failures >= 3:
                        self.stopped = True
                else:
                    self.transient_failures = 0
            if key not in self.holds or amount is None:
                return
            hold = self.holds[key]
            write_json(self.root/'charges'/f'{key}.json',{'model':model,'reserve_cny':hold,'charged_cny':amount})
            self.settled += amount
            del self.holds[key]
            if amount > hold or self.settled + sum(self.holds.values()) > self.limit:
                self.stopped = True


def run_one(q, arm, model, material, timing, root, cache, ledger, dry):
    images, legend, evidence = material
    question_id = str(q['question_id'])
    key = sha256(f'{q["dataset"]}/{q["official_split"]}/{question_id}'.encode()).hexdigest()[:24]
    model_dir = (model if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*',model) and not model.endswith('.')
                 else 'model-'+sha256(model.encode()).hexdigest()[:24])
    dest = root/'receipts'/model_dir/arm/f'{key}.json'
    if dest.is_file():
        existing = read_json(dest)
        throttled = existing['status']=='http_429' and str(existing['receipt'].get('provider_code'))=='1302'
        if existing['status'] not in {'budget_deferred','prepared','not_sent'} and not throttled:
            return 'reused'
        if throttled:
            write_json(root/'retry-log'/model_dir/arm/f'{key}-initial.json',existing)
    payload = {'profile':arm,'prompt':prompt_for(q,legend),'images':images}
    packet_key = sha256(payload['prompt'].encode('utf-8')).hexdigest()
    packet_out = root/'packets'/arm/f'{key}.json'
    checksums = [checksum(image) for image in images]
    with ledger.packet_lock:
        if not packet_out.is_file():
            write_json(packet_out,{**payload,'prompt_sha256':packet_key,'image_sha256':checksums,
                                   'evidence_packet':evidence,'timing':timing})
        else:
            frozen = read_json(packet_out)
            if (frozen['prompt_sha256'],frozen['image_sha256']) != (packet_key,checksums):
                raise ValueError(f'Frozen evidence or prompt changed for {question_id}')
    base = {k:q.get(k) for k in ('dataset','official_split','source_id','duration_group','task_type','cohort','protocol')}
    base.update(question_id=question_id, model=model, arm=arm, evidence_packet=str(packet_out),
                duration=timing['duration_s'])
    hold = reserve_cost(model,payload,ledger.rates)
    if dry:
        return 'prepared'
    with ledger.model_slots[model]:
        for pause in (2,5,12,None):
            reply = provider.answer(payload,cache/'requests',MAX_OUTPUT,model=model,
                                    authorize=lambda request_key: ledger.claim(request_key,model,hold))
            usage = cost_and_usage(model,reply.get('usage') or {},ledger.rates)
            ledger.settle(model,reply,usage['tariff_cny'])
            if reply['status'] != 'http_429' or str(reply.get('provider_code')) != '1302' or pause is None:
                break
            write_json(root/'retry-log'/model_dir/arm/f'{key}-{perf_counter():.3f}.json',
                       {'question_id':question_id,'model':model,'arm':arm,'receipt':reply})
            sleep(pause)
    answer = parse_answer(reply.get('answer'),q['options'])
    strict_answer = parse_strict_answer(reply.get('answer'),len(q['options']))
    received = reply['status']=='ok' and usage['tariff_cny'] is not None
    gold = q.get('gold_candidates') or [q['gold']]
    row = {**base,**usage,'received':received,'answer':answer,
           'correct':bool(received and answer and answer in gold),
           'strict_answer':strict_answer,'strict_correct':bool(received and strict_answer and strict_answer in gold),
           'scorable':bool(q['gold'] or q.get('gold_candidates')),
           'latency':reply.get('api_seconds'),'status':reply['status'],'receipt':reply}
    write_json(dest,row)
    print(f'{model} {question_id} {arm} {row["status"]} {reply.get("provider_code") or ""} {usage["input_tokens"] or ""}',
          flush=True)
    return row['status']


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path)
    p.add_argument('run',type=Path)
    p.add_argument('--cache',type=Path,required=True)
    p.add_argument('--model',nargs='+',default=['glm-5.3-flash'])
    p.add_argument('--provider',choices=provider.PROVIDERS,default='glm')
    p.add_argument('--tariff',nargs=3,type=float,metavar=('INPUT','CACHED','OUTPUT'),
                   help='CNY per million tokens for a single non-GLM model')
    p.add_argument('--arms',nargs='+',choices=ARMS,default=list(ARMS))
    p.add_argument('--cohort',default='long-first300')
    p.add_argument('--dataset')
    p.add_argument('--split')
    p.add_argument('--duration-group')
    p.add_argument('--upstream-script',type=Path)
    p.add_argument('--dry-run',action='store_true')
    p.add_argument('--limit',type=int,help='Restrict the planned cohort to its first N questions')
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--per-model',type=int,choices=(1,2),default=1,
                   help='Maximum concurrent standard requests for the same model')
    p.add_argument('--budget-cny',type=float)
    p.add_argument('--cash-reconciliation',type=Path,
                   help='JSON audit of previously held keys settled at zero cash. Keys still cannot be submitted again.')
    p.add_argument('--wait-for-media-seconds',type=int,default=0,
                   help='Seconds to wait for new verified media after processing the available roster')
    p.add_argument('--key-stdin',action='store_true',help='Read a standard inference key without writing it to a file')
    args = p.parse_args(argv)
    if not args.dry_run and (args.budget_cny is None or not 0 < args.budget_cny < float('inf')):
        p.error('A positive --budget-cny is required for paid standard API requests')
    if 'upstream' in args.arms and (not args.upstream_script or not args.upstream_script.is_file()):
        p.error('Use --upstream-script pointing to the installed upstream understand.py')
    if not 1 <= args.workers <= 12 or args.limit is not None and args.limit < 1:
        p.error('Use 1–12 workers and a positive question limit')
    if args.provider == 'glm':
        if args.tariff or any(model not in PRICES for model in args.model):
            p.error('Use the registered GLM models and their pinned tariffs')
        rates = PRICES
    else:
        if len(args.model)!=1 or not args.tariff or any(not math.isfinite(x) or x<0 for x in args.tariff):
            p.error('A compatible endpoint needs one model and its three nonnegative CNY tariff values')
        rates = dict.fromkeys(args.model,tuple(args.tariff))
    if not args.dry_run:
        key_name = 'GLM_STANDARD_API_KEY' if args.provider=='glm' else 'JOINTHD_API_KEY'
        token = getpass('Authorized API key: ') if args.key_stdin else os.environ.get(key_name)
        if not token:
            p.error(f'Supply {key_name} or use --key-stdin')
        os.environ['JOINTHD_API_KEY'] = token
        os.environ['JOINTHD_PROVIDER'] = args.provider
        if args.provider=='glm':
            os.environ['JOINTHD_API_BASE'] = provider.PROVIDERS['glm'][0]
            for env in ('JOINTHD_IMAGE_DETAIL','JOINTHD_MAX_TOKENS_FIELD'):
                os.environ.pop(env,None)
    run = args.run.resolve()
    cache = args.cache.resolve()
    roster = [q for q in read_json(args.manifest)
              if (args.cohort=='all' or q['cohort']==args.cohort)
              and (not args.dataset or q['dataset']==args.dataset)
              and (not args.split or q['official_split']==args.split)
              and (not args.duration_group or q['duration_group']==args.duration_group)]
    if args.cohort=='all':
        roster.sort(key=lambda q:q['cohort']!='long-first300')
    if args.limit:
        roster = roster[:args.limit]
    if not roster or {q.get('protocol') for q in roster} != {PROTOCOL}:
        p.error('Cohort must contain the frozen visual protocol')
    reconciled = []
    if args.cash_reconciliation:
        reconciled = read_json(args.cash_reconciliation).get('zero_cash_closed_keys',[])
        if not isinstance(reconciled,list) or not reconciled:
            p.error('Cash reconciliation must contain zero_cash_closed_keys')
        for key in reconciled:
            if not isinstance(key,str) or not re.fullmatch('[0-9a-f]{64}',key):
                p.error('Cash reconciliation requires existing SHA-256 request keys')
            charge = run/'charges'/f'{key}.json'
            if not charge.is_file() or read_json(charge)['charged_cny'] is not None:
                p.error('Cash reconciliation keys must identify unresolved records in this run')
    ledger = Ledger(run,args.budget_cny or 0.,args.per_model,rates,reconciled)
    planned = {(q['dataset'],q['official_split'],q['question_id']) for q in roster}
    stop_file = run/'pause-requested'

    def stopped():
        return stop_file.exists() or ledger.stopped or set(args.model) <= ledger.blocked_models

    print(json.dumps({'planned_questions':len(roster),'media_ready':sum(bool(q.get('video')) for q in roster),
                      'models':args.model,'arms':args.arms,'budget_cny':args.budget_cny,
                      'prior_cost_cny':ledger.settled,'prior_reserve_cny':sum(ledger.holds.values())}),flush=True)

    def run_pass(pool, pending, grouped, materials):
        for video, questions in grouped.items():
            if stopped():
                break
            try:
                packets, timing = packet_for(video,cache,materials,args.upstream_script)
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                failure_id = sha256((video+','.join(materials)).encode()).hexdigest()[:24]
                write_json(run/'preparation-failures'/f'{failure_id}.json',
                           {'source_id':questions[0]['source_id'],'arms':materials,'error':str(error)})
                print(f'Preparation failed: {questions[0]["source_id"]} {materials}: {error}',flush=True)
                continue
            for q in questions:
                for arm in materials:
                    for model in args.model:
                        if stopped() or model in ledger.blocked_models:
                            continue
                        pending.add(pool.submit(run_one,q,arm,model,packets[arm],timing,run,cache,ledger,args.dry_run))
                        if len(pending) >= 2*args.workers:
                            complete, pending = wait(pending,return_when=FIRST_COMPLETED)
                            for task in complete:
                                task.result()
        return pending

    seen = set()
    idle = perf_counter()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        pending = set()
        while not stopped():
            grouped = defaultdict(list)
            for q in roster:
                ident = q['dataset'],q['official_split'],q['question_id']
                if ident not in seen and q.get('video') and Path(q['video']).is_file():
                    grouped[q['video']].append(q)
                    seen.add(ident)
            if grouped:
                for group in (('uniform16','atlas16','uniform32'),('upstream',)):
                    materials = [arm for arm in group if arm in args.arms]
                    if materials:
                        pending = run_pass(pool,pending,grouped,materials)
                idle = perf_counter()
            if seen==planned or perf_counter()-idle >= args.wait_for_media_seconds:
                break
            sleep(5)
            roster = [q for q in read_json(args.manifest)
                      if (q['dataset'],q['official_split'],q['question_id']) in planned]
            if args.cohort=='all':
                roster.sort(key=lambda q:q['cohort']!='long-first300')
        for task in pending:
            task.result()
    print(json.dumps({'charged_cny':ledger.settled,'unconfirmed_reserved_cny':sum(ledger.holds.values()),
                      'remaining_cap_cny':ledger.limit-ledger.settled-sum(ledger.holds.values()),
                      'halted':ledger.stopped,'paused':stop_file.exists(),
                      'blocked_models':sorted(ledger.blocked_models)}),flush=True)
