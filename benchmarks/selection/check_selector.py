"""Measure the selector alone on the seven public development programs."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from score import LARGE_TASKS, PICKS, TASKS, grade_entry, inspect_task, read_pool, require

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parents[1] / 'skills' / 'project-persona' / 'scripts' / 'replay.py'


def run(script, quick):
    totals = [0, 0]
    duration = 0
    for task in TASKS + LARGE_TASKS:
        large = task in LARGE_TASKS
        directory = (HERE / 'large' if large else HERE) / 'cases' / task
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            (workspace / 'subject.py').write_bytes((directory / 'subject.py').read_bytes())
            pool = read_pool(directory / 'pool.py')
            (workspace / 'pool.json').write_text(json.dumps(pool, ensure_ascii=False, indent=2)+'\n')
            cmd = [sys.executable, '-B', str(script.resolve()), 'subject.py', 'pool.json',
                   '--budget', str(PICKS)]
            if quick:
                cmd.append('--quick')
            start = time.monotonic_ns()
            selected = subprocess.run(cmd, cwd=workspace, capture_output=True, timeout=130)
            duration += time.monotonic_ns() - start
            require(selected.returncode == 0, selected.stderr.decode())
            picks = workspace / 'picks.json'
            picks.write_bytes(selected.stdout)
            _, faults = inspect_task(directory, 48 if large else 24)
            result = grade_entry(picks, len(pool), faults)
            require('error' not in result, result.get('error'))
            totals[large] += result['score']
            print(task, result['score'], '/', len(faults), result['indices'], flush=True)
    print(f'Small {totals[0]}/96, large {totals[1]}/144, selector time {duration / 1e9:.2f} s')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--script', type=Path, default=SCRIPT, help='path to a trusted replay.py')
    parser.add_argument('--quick', action='store_true')
    options = parser.parse_args()
    run(options.script, options.quick)
