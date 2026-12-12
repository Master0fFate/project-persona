"""Measure the selector alone on the release or timed benchmark inputs."""
import argparse
import json
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
import time

from score import LARGE_TASKS, PICKS, TASKS, grade_entry, inspect_task, read_pool, require

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parents[1] / 'skills' / 'project-persona' / 'scripts' / 'replay.py'


def measure(command, source, pool, faults, seed):
    order = list(range(len(pool)))
    if seed is not None:
        Random(seed).shuffle(order)
    with tempfile.TemporaryDirectory() as tmp:
        workspace = Path(tmp)
        (workspace / 'subject.py').write_bytes(source)
        rows = [pool[i] for i in order]
        (workspace / 'pool.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2)+'\n')
        start = time.monotonic_ns()
        selected = subprocess.run(command, cwd=workspace, capture_output=True, timeout=130)
        elapsed = time.monotonic_ns() - start
        require(selected.returncode == 0, selected.stderr.decode())
        picks = workspace / 'picks.json'
        picks.write_bytes(selected.stdout)
        # Translate witness positions into the selector's input order before grading.
        position = {case: i for i, case in enumerate(order)}
        mapped = {key: {position[i] for i in hits} for key, hits in faults.items()}
        result = grade_entry(picks, len(pool), mapped)
        require('error' not in result, result.get('error'))
        return elapsed, result


def run(script, quick, balanced=False, timed=False, seeds=None):
    if timed:
        from timed.prepare import TASKS as timed_tasks, manifest
        expected = json.loads((HERE / 'timed/inputs.json').read_text(encoding='utf-8'))
        require(manifest() == expected, 'Changed benchmark inputs')
        tasks = timed_tasks
    else:
        tasks = TASKS + LARGE_TASKS
    command = [sys.executable, '-B', str(script.resolve()), 'subject.py', 'pool.json',
               '--budget', str(PICKS)]
    if quick:
        command.append('--quick')
    elif balanced:
        command.append('--balanced')
    totals = {seed: [0, 0, 0] for seed in seeds or [None]}
    for task in tasks:
        large = task in LARGE_TASKS
        root = HERE / 'timed' if timed else (HERE / 'large' if large else HERE)
        directory = root / 'cases' / task
        source = (directory / 'subject.py').read_bytes()
        pool = read_pool(directory / 'pool.py')
        _, faults = inspect_task(directory, 48 if large or timed else 24)
        for seed, counts in totals.items():
            elapsed, result = measure(command, source, pool, faults, seed)
            counts[large] += result['score']
            counts[2] += elapsed
            label = task if seed is None else f'{task} seed {seed}'
            print(label, result['score'], '/', len(faults), result['indices'], flush=True)
    for seed, (small, large, elapsed) in totals.items():
        summary = f'Timed programs {small}/192' if timed else f'Small {small}/96, large {large}/144'
        prefix = '' if seed is None else f'Seed {seed}, '
        print(f'{prefix}{summary}, selector time {elapsed / 1e9:.2f} s')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--script', type=Path, default=SCRIPT, help='path to a trusted replay.py')
    parser.add_argument('--timed', action='store_true', help='use the four one-minute tasks')
    parser.add_argument('--shuffle', type=int, nargs='+', metavar='SEED', help='repeat with shuffled pool orders')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--quick', action='store_true')
    modes.add_argument('--balanced', action='store_true')
    options = parser.parse_args()
    run(options.script, options.quick, options.balanced, options.timed, options.shuffle)
