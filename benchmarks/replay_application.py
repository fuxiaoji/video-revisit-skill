"""Recompute matched instructional results from the released non-media data."""
from collections import Counter
import csv
from pathlib import Path


def replay(path):
    with path.open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    required = 18
    good = Counter((r['model'], r['source']) for r in rows if r['status'] in ('ok', 'local'))
    for model in sorted({r['model'] for r in rows}):
        cohort = [r for r in rows if r['model'] == model]
        paired = {r['source'] for r in cohort if good[model,r['source']] == required}
        print(f'{model}: {len(paired)} fully paired videos')
        for arm in ('joint', 'uniform', 'upstream'):
            all_turns = [r for r in cohort if r['method'] == arm]
            complete = [r for r in all_turns if r['source'] in paired]
            count = sum(r['status'] in ('ok', 'local') for r in all_turns)
            tokens = sum(int(r['input']) for r in complete)
            task_scores = ' '.join(
                f"{task}={sum(int(r['hits']) for r in complete if r['task']==task)}/"
                f"{sum(int(r['planned_facts']) for r in complete if r['task']==task)}"
                for task in ('overview', 'chapter', 'fact', 'compare', 'detail', 'original'))
            print(f'  {arm}: {count}/{len(all_turns)} turns, {tokens:,} input, {task_scores}')


if __name__ == '__main__':
    replay(Path(__file__).resolve().parent / 'data/final-application.csv')
