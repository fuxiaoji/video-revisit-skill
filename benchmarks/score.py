"""Recompute accuracy and standardized cost from anonymous projected receipts."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
import sys


def score(path, planned):
    arms=defaultdict(dict)
    with open(path,encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            previous=arms[r['arm']].get(r['qid'])
            if previous is None or r.get('received','true').lower() in ('true','1'):
                arms[r['arm']][r['qid']]=r
    results={}
    for arm,rows in arms.items():
        seen=[r for r in rows.values() if r.get('received','true').lower() in ('true','1')]
        results[arm]={'correct':sum(r['correct'].lower() in ('true','1') for r in seen), 'planned':planned,
                      'received':len(seen),
                      'mean_input':sum(int(r['prompt_tokens']) for r in seen)/len(seen) if seen else None,
                      'mean_standardized_cny':sum((int(r['prompt_tokens'])+4*int(r['output_tokens']))/1e6
                                                  for r in seen)/len(seen) if seen else None}
    return results


if __name__=='__main__':
    if sys.argv[1:2] == ['public']:
        from public_panel import ARMS, PRICES
        from public_score import score_public
        from jointhd.media import read_json, write_json
        parser=argparse.ArgumentParser(description='Score public benchmark receipts')
        parser.add_argument('manifest',type=Path)
        parser.add_argument('run',type=Path)
        parser.add_argument('--output',type=Path,required=True)
        parser.add_argument('--model',nargs='+',default=list(PRICES))
        parser.add_argument('--receipts-jsonl',type=Path,
                            help='Recompute an exported snapshot using its anonymous projected manifest')
        args=parser.parse_args(sys.argv[2:])
        receipts = None
        if args.receipts_jsonl:
            with args.receipts_jsonl.open(encoding='utf-8') as stream:
                receipts = [json.loads(line) for line in stream if line.strip()]
        write_json(args.output,score_public(read_json(args.manifest),args.run,args.model,list(ARMS),receipts=receipts))
        sys.exit(0)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv')
    parser.add_argument('--planned',type=int,required=True)
    args=parser.parse_args()
    print(json.dumps(score(args.csv,args.planned),indent=2))
