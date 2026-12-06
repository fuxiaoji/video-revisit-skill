"""Score public benchmark receipts against the complete declared roster."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
from math import fsum
from pathlib import Path
from statistics import mean, median

from jointhd.choices import parse_choice
from jointhd.media import read_json, write_json


def identity(row):
    return row['dataset'],row['official_split'],str(row['question_id'])


def rescore(manifest, receipts):
    """Reparse archived replies while preserving the scores originally recorded."""
    planned = {identity(q):q for q in manifest}
    for row in receipts:
        q = planned.get(identity(row))
        if q is None or q['protocol'] != row['protocol']:
            continue
        gold = q.get('gold_candidates') or [q['gold']]
        strict_answer = row.get('strict_answer',row['answer'])
        strict_correct = row.get('strict_correct',row['correct'])
        answer = parse_choice((row.get('receipt') or {}).get('answer'),q['options'])
        yield {**row,'answer':answer,'correct':bool(row['received'] and answer and answer in gold),
               'strict_answer':strict_answer,'strict_correct':strict_correct}


def summarize(rows, planned=None, verified_media=None):
    valid = [row for row in rows if row['received']]
    scoreable = [row for row in valid if row['scorable']]
    correct = sum(row['correct'] for row in scoreable)

    def measure(name, method):
        values = [row[name] for row in valid if row.get(name) is not None]
        return method(values) if values else None

    result = {'received':len(valid),'scoreable':len(scoreable),'correct':correct,
              'accuracy':correct/len(scoreable) if scoreable else None,
              'invalid_answer':sum(not row['answer'] for row in valid),
              'mean_input':measure('input_tokens',mean),'mean_output':measure('output_tokens',mean),
              'mean_cached':measure('cached_tokens',mean),'mean_reasoning':measure('reasoning_tokens',mean),
              'mean_tariff_cny':measure('tariff_cny',mean),'sum_tariff_cny':measure('tariff_cny',fsum),
              'median_latency_s':measure('latency',median),
              'attempt_statuses':dict(Counter(row['status'] for row in rows))}
    if planned is not None:
        result.update(planned=planned,verified_media=verified_media,
                      correctness_over_plan=correct/planned if planned else None,
                      missing_media=planned-verified_media,missing_receipts=planned-len(valid))
    return result


def report(manifest, receipts, models, arms):
    planned = {identity(q):q for q in manifest}
    if len(planned)!=len(manifest):
        raise ValueError('Duplicate official question key in the roster')
    by = defaultdict(dict)
    for row in receipts:
        key = identity(row)
        if key in planned and row['protocol']==planned[key]['protocol']:
            previous = by[row['model'],row['arm']].get(key)
            if previous is not None:
                raise ValueError(f'Duplicate receipt for {row["model"]}/{row["arm"]}/{key}')
            by[row['model'],row['arm']][key] = row
    scope = {}
    for model in models:
        arm_map = {arm:by[model,arm] for arm in arms}
        available = {arm:{k for k,row in rows.items() if row['received'] and row['scorable']}
                     for arm,rows in arm_map.items()}
        common = set.intersection(*available.values()) if available else set()
        paired = {}
        for left,right in combinations(arms,2):
            ids = available[left] & available[right]
            a,b = arm_map[left],arm_map[right]
            result_a = summarize([a[k] for k in ids])
            result_b = summarize([b[k] for k in ids])
            price_a, price_b = result_a['mean_tariff_cny'],result_b['mean_tariff_cny']
            paired[left+'/'+right] = {
                'n':len(ids),'sources':len({(planned[k]['dataset'],planned[k]['source_id']) for k in ids}),
                'left':result_a,'right':result_b,
                'left_only_correct':sum(a[k]['correct'] and not b[k]['correct'] for k in ids),
                'right_only_correct':sum(b[k]['correct'] and not a[k]['correct'] for k in ids),
                'relative_tariff_right_vs_left':(price_b-price_a)/price_a if price_a and price_b is not None else None}
        counts = Counter()
        task_keys = defaultdict(set)
        for q in manifest:
            labels = q['task_type'] if isinstance(q['task_type'],list) else [q['task_type']]
            counts.update(labels)
            for label in labels:
                task_keys[label].add(identity(q))
        task_results = {}
        for arm, rows in arm_map.items():
            tasks = defaultdict(list)
            for item in rows.values():
                value = item['task_type']
                for label in value if isinstance(value,list) else [value]:
                    tasks[label].append(item)
            task_results[arm] = {task:summarize(tasks[task],n,sum(bool(q.get('video')) for q in manifest
                                if task in (q['task_type'] if isinstance(q['task_type'],list) else [q['task_type']])))
                                 for task,n in sorted(counts.items())}
        result = {
            'arms':{arm:summarize(list(rows.values()),len(planned),sum(bool(q.get('video')) for q in manifest))
                    for arm,rows in arm_map.items()},
            'paired':paired,'by_task':task_results,
            'all_arms_paired':{'n':len(common),'sources':len({planned[k]['source_id'] for k in common}),
                               'arms':{arm:summarize([rows[k] for k in common]) for arm,rows in arm_map.items()}}}
        if 'uniform16' in available and 'atlas16' in available:
            left,right = arm_map['uniform16'],arm_map['atlas16']
            ab = available['uniform16'] & available['atlas16']
            result['paired_u16_atlas16_by_task'] = {
                label:{'n':len(keys & ab),'uniform16_correct':sum(left[k]['correct'] for k in keys & ab),
                       'atlas16_correct':sum(right[k]['correct'] for k in keys & ab)}
                for label, keys in sorted(task_keys.items())}
        if manifest and {q['dataset'] for q in manifest} == {'MLVU'}:
            result['mlvu_macro'] = {}
            for arm,stats in task_results.items():
                task_accuracies = [x['accuracy'] for x in stats.values()]
                result['mlvu_macro'][arm] = (mean(task_accuracies) if task_accuracies and all(
                    score is not None for score in task_accuracies) else None)
        scope[model] = result
    if models and arms:
        shared = set.intersection(*({k for k,row in by[model,arm].items()
                                     if row['received'] and row['scorable']}
                                    for model in models for arm in arms))
        scope['cross_model_common'] = {
            'n':len(shared),
            'sources':len({(planned[k]['dataset'],planned[k]['source_id']) for k in shared}),
            'models':{model:{arm:summarize([by[model,arm][k] for k in shared]) for arm in arms}
                      for model in models}}
    return scope


def score_public(manifest, run, models, arms, *, receipts=None):
    if receipts is None:
        receipts = [read_json(path) for path in (run/'receipts').glob('*/*/*.json')]
    all_data = defaultdict(list)
    for q in manifest:
        all_data[(q['dataset'],q['official_split'],q['duration_group'])].append(q)
        all_data[(q['dataset'],q['official_split'],'all')].append(q)
        if q['cohort']=='long-first300':
            all_data[(q['dataset'],q['official_split'],'long-first300')].append(q)
    charges = [read_json(path) for path in (run/'charges').glob('*.json')]
    return {'tariff_settled_cny':fsum(r['charged_cny'] for r in charges if r['charged_cny'] is not None),
            'unconfirmed_reserve_cny':fsum(r['reserve_cny'] for r in charges if r['charged_cny'] is None),
            'api_metered_receipts':sum(row['received'] for row in receipts),
            'scopes':{'/'.join(key):report(roster,receipts,models,arms) for key,roster in sorted(all_data.items())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roster',type=Path)
    parser.add_argument('run',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--models',nargs='+',required=True)
    parser.add_argument('--arms',nargs='+',default=['uniform16','atlas16','uniform32','upstream'])
    args = parser.parse_args()
    manifest = read_json(args.roster)
    rows = list(rescore(manifest,[read_json(p) for p in sorted((args.run/'receipts').glob('*/*/*.json'))]))
    strict = [{**r,'answer':r['strict_answer'],'correct':r['strict_correct']} for r in rows]
    results = {key:score_public(manifest,args.run,args.models,args.arms,receipts=records)
               for key,records in (('strict',strict),('revised',rows))}
    write_json(args.output,results)


if __name__ == '__main__':
    main()
