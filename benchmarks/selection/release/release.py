"""Prepare, check and score the seven-program timed comparison."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from score import ARMS, LARGE_TASKS, TASKS, grade_entry, inspect_task, read_pool, require
from verify_suites import verify_files

NAMES = sorted(TASKS + LARGE_TASKS)
ROUNDS = (1, 2, 3)
SKILL = HERE.parents[2] / 'skills' / 'project-persona'


def jobs():
    for run in ROUNDS:
        for index, arm in enumerate(ARMS if run % 2 else reversed(ARMS)):
            yield f'r{run}{index+1}', run, arm


def case(name):
    return (HERE.parent / 'large' if name in LARGE_TASKS else HERE.parent) / 'cases' / name


def materials():
    records = {}
    for folder in (HERE.parent, HERE.parent / 'large'):
        for line in (folder / 'inputs.sha256').read_text().splitlines():
            name, size, digest = line.split()
            records[name] = (int(size), digest)
    files = {'clock.py': (HERE / 'clock.py').read_bytes()}
    for name in NAMES:
        subject = case(name)
        pool = read_pool(subject / 'pool.py')
        bundle = {key: (subject / key).read_bytes() for key in ('subject.py', 'brief.md')}
        bundle['pool.json'] = (json.dumps(pool, ensure_ascii=False, indent=2) + '\n').encode()
        digest = sha256(b''.join(bundle.values())).hexdigest()
        require((len(pool), digest) == records[name], f'Input changed for {name}')
        files.update({f'cases/{name}/{key}': raw for key, raw in bundle.items()})
    return files


def prepare(root, check):
    shared = materials()
    conditions = {'standard': 'Use your normal approach without any skills.',
                  'persona': 'Use Project Persona in ./skill. You are the assigned test author. Read skill/references/replay.md first.'}
    for key, run, arm in jobs():
        folder = root / key
        if not check:
            folder.mkdir(parents=True, exist_ok=False)
        files = shared.copy()
        files['assignment.txt'] = (conditions[arm] + '\n').encode() + (HERE / 'assignment.txt').read_bytes()
        if arm == 'persona':
            for path in SKILL.rglob('*'):
                if path.is_file() and '__pycache__' not in path.parts:
                    files['skill/' + path.relative_to(SKILL).as_posix()] = path.read_bytes()
        for name, data in files.items():
            dest = folder / name
            if not check:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
            require(dest.read_bytes() == data, f'Input mismatch in {dest}')
        print(key, run, arm, flush=True)


def pairs(items):
    result = {}
    for k, v in items:
        require(k not in result, 'Duplicate key')
        result[k] = v
    return result


def submission(folder):
    raw = (folder / 'selection.json').read_bytes()
    receipt = json.loads((folder / 'receipt.json').read_text())
    require(receipt['sha256'] == sha256(raw).hexdigest(), f'Hash mismatch in {folder}')
    start, end = receipt['start_ns'], receipt['end_ns']
    require(type(start) is type(end) is int and 0 < start < end, f'Invalid clock in {folder}')
    try:
        data = json.loads(raw, object_pairs_hook=pairs)
        require(type(data) is dict and sorted(data) == NAMES, 'Expected one list per task')
    except (ValueError, RecursionError):
        data = {}
    return end-start, data


def verify(suites=False):
    materials()
    submissions = {key: submission(HERE / 'submissions' / key) for key, _, _ in jobs()}
    rounds = [dict(run=j) for j in ROUNDS]
    for key, run, arm in jobs():
        rounds[run-1][arm] = dict(id=key, elapsed_ns=submissions[key][0], score=0, tasks={})
    paired = dict(both=0, standard_only=0, persona_only=0, neither=0)
    valid = True
    possible = 0
    for name in NAMES:
        count = 48 if name in LARGE_TASKS else 24
        info, detections = inspect_task(case(name), count)
        print(name, info['pool_size'], count, flush=True)
        for key, run, arm in jobs():
            row = rounds[run-1][arm]
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                path = root / 'pick.json'
                path.write_text(json.dumps(submissions[key][1].get(name)), encoding='utf-8')
                entry = grade_entry(path, info['pool_size'], detections)
                if 'error' in entry:
                    valid = False
                elif suites:
                    verify_files(case(name), path, entry, root, f'{key}/{name}')
                row['tasks'][name] = entry
                row['score'] += entry['score']
        for row in rounds:
            a, b = [set(row[g]['tasks'][name]['caught']) for g in ARMS]
            paired['both'] += len(a & b)
            paired['standard_only'] += len(a - b)
            paired['persona_only'] += len(b - a)
            paired['neither'] += count - len(a | b)
            possible += count
    totals = {}
    for arm in ARMS:
        score = sum(row[arm]['score'] for row in rounds)
        ns = sum(row[arm]['elapsed_ns'] for row in rounds)
        totals[arm] = dict(score=score, missed=possible-score, elapsed_ns=ns)
    diff = [row['persona']['score']-row['standard']['score'] for row in rounds]
    a, b = [totals[g]['elapsed_ns'] for g in ARMS]
    return dict(possible=possible, valid=valid, totals=totals, paired=paired,
                difference_points=round(100*sum(diff)/possible, 3),
                less_time_percent=round(100*(1-b/a), 3) if valid else None,
                detection_target=valid and min(diff)>0 and 10*sum(diff)>=possible,
                time_target=valid and 5*b<=4*a, rounds=rounds)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--prepare', type=Path)
    mode.add_argument('--check', type=Path)
    mode.add_argument('--write', action='store_true')
    parser.add_argument('--suites', action='store_true')
    args = parser.parse_args()
    if args.prepare or args.check:
        prepare(args.prepare or args.check, bool(args.check))
    else:
        data = verify(args.suites)
        path = HERE / 'results.json'
        if args.write:
            path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
        require(data == json.loads(path.read_text(encoding='utf-8')), 'Results differ from archive')
        print({k: v for k, v in data.items() if k != 'rounds'})
