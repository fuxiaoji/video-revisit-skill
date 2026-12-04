"""Recompute accuracy and standardized cost from anonymous projected receipts."""
import argparse
import csv
import json
from collections import defaultdict


def score(path, planned):
    arms=defaultdict(list)
    with open(path,encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            arms[r['arm']].append(r)
    return {a:{'correct':sum(r['correct'].lower() in ('true','1') for r in xs), 'planned':planned,
               'received':len(xs), 'mean_input':sum(int(r['prompt_tokens']) for r in xs)/len(xs),
               'mean_standardized_cny':sum((int(r['prompt_tokens'])+4*int(r['output_tokens']))/1e6 for r in xs)/len(xs)}
            for a,xs in arms.items()}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv')
    parser.add_argument('--planned',type=int,required=True)
    args=parser.parse_args()
    print(json.dumps(score(args.csv,args.planned),indent=2))
