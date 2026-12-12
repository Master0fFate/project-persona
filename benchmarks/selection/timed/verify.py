"""Recompute both timed comparisons from the fixed inputs and submitted arrays."""
import argparse
from hashlib import sha256
import json
from math import comb
from pathlib import Path
import tempfile

from prepare import HERE, PHASES, TASKS, jobs, manifest
from score import ARMS, PICKS, grade_entry, inspect_task, require
from verify_suites import verify_files


def check_rail_bound(detections, size):
    # This certificate was found after grading. Every input exposes at most two
    # faults from this group, so ten inputs miss at least ten of the thirty.
    limited = (5, 6, 8, 9, 11, 12, 13, 14, 15, 16, 17, 22, 23, 25, 26, 27,
               28, 29, 34, 35, 36, 37, 38, 39, 43, 44, 45, 46, 47, 48)
    counts = [0] * size
    for key in limited:
        for i in detections[key]:
            counts[i] += 1
    require(max(counts) <= 2, 'Rail upper bound no longer holds')


def receipt(folder, phase):
    path = folder / f'{phase}.json'
    data = json.loads((folder / f'{phase}-receipt.json').read_text())
    start, end = data['start_ns'], data['end_ns']
    require(type(start) is type(end) is int and 0 < start < end, f'Invalid clock for {path}')
    require(sha256(path.read_bytes()).hexdigest() == data['sha256'], f'Changed submission {path}')
    return start, end


def elapsed(folder):
    start, first = receipt(folder, 'first')
    again, review = receipt(folder, 'review')
    require(start == again and first < review, f'Inconsistent clock in {folder}')
    return {'first': first-start, 'review': review-start}


def summarize(rows, possible):
    totals = {}
    counts = dict(both=0, standard_only=0, persona_only=0, neither=0)
    for row in rows:
        a, b = [set(row[g]['caught']) for g in ARMS]
        counts['both'] += len(a & b)
        counts['standard_only'] += len(a - b)
        counts['persona_only'] += len(b - a)
        counts['neither'] += row['faults'] - len(a | b)
    for arm in ARMS:
        seconds = sum(row[arm]['elapsed_ns'] for row in rows) / 1e9
        score = sum(row[arm]['score'] for row in rows)
        totals[arm] = dict(seconds=round(seconds, 3), detected=score, missed=possible-score,
                           invalid=sum('error' in row[arm] for row in rows))
    delta = totals['persona']['detected'] - totals['standard']['detected']
    a, b = [sum(row[g]['elapsed_ns'] for row in rows) for g in ARMS]
    valid = not any(t['invalid'] for t in totals.values())
    require(sum(counts.values()) == possible, 'Unexpected number of comparisons')
    return dict(possible=possible, totals=totals, paired=counts,
                difference_points=round(100*delta/possible, 3),
                less_time_percent=round(100*(1-b/a), 3) if valid else None,
                detection_target=valid and 10*delta >= possible,
                time_target=valid and 5*b <= 4*a, tasks=rows)


def verify(check_inputs=False, suites=False, archive=HERE):
    require(manifest() == json.loads((HERE / 'inputs.json').read_text()), 'Changed benchmark inputs')
    phases = {phase: [] for phase in PHASES}
    expectation = 0.0
    for task in TASKS:
        case = HERE / 'cases' / task
        info, detections = inspect_task(case, 48)
        n = info['pool_size']
        require(not any(f['exception_count'] for f in info['faults']), f'Fault raised in {task}')
        print(f'{task}: {n} inputs and {len(detections)} distinct, observable faults', flush=True)
        if task == 'rail':
            check_rail_bound(detections, n)
        if check_inputs:
            continue
        expectation += sum(1 - comb(n-len(affected), PICKS)/comb(n, PICKS)
                           for affected in detections.values())
        for phase in PHASES:
            row = dict(task=task, faults=len(detections))
            for key, name, arm in jobs():
                if name != task:
                    continue
                folder = archive / 'submissions' / key
                path = folder / f'{phase}.json'
                result = grade_entry(path, n, detections)
                row[arm] = dict(id=key, elapsed_ns=elapsed(folder)[phase], **result)
                if suites and 'error' not in result:
                    with tempfile.TemporaryDirectory() as tmp:
                        verify_files(case, path, result, Path(tmp), f'{key}/{phase}')
            phases[phase].append(row)
    if not check_inputs:
        return dict(random_expected=round(expectation, 3),
                    **{phase: summarize(rows, 48*len(TASKS)) for phase, rows in phases.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--inputs', action='store_true', help='check the fixtures before collection')
    mode.add_argument('--write', action='store_true', help='save recomputed results')
    parser.add_argument('--suites', action='store_true', help='also run executable tests')
    parser.add_argument('--rerun', action='store_true', help='use the second set of timed submissions')
    args = parser.parse_args()
    archive = HERE / 'rerun' if args.rerun else HERE
    data = verify(args.inputs, args.suites, archive)
    if data:
        path = archive / 'results.json'
        if args.write:
            path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
        require(data == json.loads(path.read_text(encoding='utf-8')), 'Results differ from archive')
        for phase in PHASES:
            print(phase, {k: v for k, v in data[phase].items() if k != 'tasks'})
