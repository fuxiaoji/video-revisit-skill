"""Optional portable held-out panel runner using local media and a compatible API."""
import argparse
import csv
import json
from pathlib import Path
import re
import sys

from jointhd.cli import execute, parser as cli_parser


FIELDS=('qid','source','arm','received','correct','answer','prompt_tokens','output_tokens')


def choose(question):
    options=question['options']
    if not options:
        raise ValueError('The optional QA benchmark expects multiple choice options')
    choices='\n'.join(f'{chr(65+i)}. {option}' for i,option in enumerate(options))
    return f'{question["question"]}\n{choices}\nEnd the answer with a line containing only the option letter.'


def parse_answer(text, options):
    lines=[x.strip() for x in text.splitlines() if x.strip()]
    matched=re.fullmatch(r'(?:\*\*)?([A-Z])(?:\*\*)?\.?',lines[-1]) if lines else None
    if matched and ord(matched[1])-65<len(options):
        return matched[1]
    return ''


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--cache',type=Path,required=True)
    p.add_argument('--profile',choices=['fast','balanced'],default='balanced')
    p.add_argument('--limit',type=int,required=True,help='Explicit maximum questions to request')
    args=p.parse_args()
    if args.limit<1:
        p.error('--limit must be positive')
    questions=json.loads(args.manifest.read_text(encoding='utf-8'))
    existing=set()
    if args.output.exists():
        with args.output.open(encoding='utf-8',newline='') as report:
            existing={(row['qid'],row['arm']) for row in csv.DictReader(report)
                      if row['received'].lower() in ('true','1')}
    with args.output.open('a',encoding='utf-8',newline='') as report:
        writer=csv.DictWriter(report,fieldnames=FIELDS)
        if report.tell()==0:
            writer.writeheader()
        for case in questions[:args.limit]:
            key=(case['id'],args.profile)
            if key in existing:
                continue
            options=cli_parser().parse_args(['--cache',str(args.cache),'ask',case['video'],choose(case),
                                            '--profile',args.profile,'--answer','--max-tokens','160'])
            result=execute(options)
            receipt=result['receipt']
            usage=receipt.get('usage') or {}
            answer=parse_answer(receipt.get('answer') or '',case['options'])
            writer.writerow(dict(qid=case['id'],source=case['source'],arm=args.profile,received=bool(usage),
                                 correct=answer==case['answer'],answer=answer,
                                 prompt_tokens=usage.get('prompt_tokens',0),output_tokens=usage.get('completion_tokens',0)))
            report.flush()


if __name__=='__main__':
    if sys.argv[1:2] == ['public']:
        from public_panel import main as public_main
        public_main(sys.argv[2:])
    else:
        main()
