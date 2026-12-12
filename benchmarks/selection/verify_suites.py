"""Generate real unittest suites from both sets of picks and replay each altered module."""
import json
import argparse
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REPLAY = HERE.parents[1] / 'skills' / 'project-persona' / 'scripts' / 'replay.py'


def run(root, *args):
    return subprocess.run([sys.executable, '-B', *args], cwd=root, capture_output=True,
                          text=True, timeout=30)


def verify(task, group, round_id, metrics, root):
    label = f'{task}/{group}/{round_id}'
    case = HERE / 'cases' / task
    indices = HERE / 'submissions' / group / round_id / f'{task}.json'
    verify_files(case, indices, metrics, root, label)


def verify_files(case, indices, metrics, root, label):
    """Run an archived selection as executable tests on every changed copy."""
    subject = root / 'subject.py'
    source = (case / 'subject.py').read_text(encoding='utf-8')
    subject.write_text(source, encoding='utf-8')
    pool = runpy.run_path(str(case / 'pool.py'))['cases']()
    (root / 'pool.json').write_text(json.dumps(pool), encoding='utf-8')
    # Selection is fixed. The audit here only checks IDs and writes the approved examples.
    built = run(root, REPLAY, subject, 'pool.json', '--budget', '10', '--audit', indices,
                '--limit', '1', '--approved-tests')
    if built.returncode:
        raise ValueError(f'{label} invalid selection: {built.stderr}')
    suite = root / 'test_examples.py'
    suite.write_text(built.stdout, encoding='utf-8')
    clean = run(root, suite)
    if clean.returncode or 'Ran 1 test' not in clean.stderr or 'OK' not in clean.stderr:
        raise ValueError(f'{label} failed on original: {clean.stderr}')
    caught = []
    faults = json.loads((case / 'faults.json').read_text(encoding='utf-8'))
    for fault in faults:
        changed = source.replace(fault['old'], fault['new'], 1)
        subject.write_text(changed, encoding='utf-8')
        trial = run(root, suite)
        if trial.returncode:
            if 'AssertionError' not in trial.stderr or 'ERROR:' in trial.stderr:
                raise ValueError(f'{label}, {fault["id"]} invalid run: {trial.stderr}')
            caught.append(fault['id'])
    if sorted(caught) != sorted(metrics['caught']):
        raise ValueError(f'{label} disagrees with scorer, detected {caught}')
    print(f'{label}: passed on original, confirmed {len(caught)}/{len(faults)}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--large", action="store_true")
    global HERE
    if parser.parse_args().large:
        HERE = HERE / "large"
    report = json.loads((HERE / 'results.json').read_text(encoding='utf-8'))
    for group, runs in report['runs'].items():
        for round_id, sample in runs.items():
            for task, metrics in sample['tasks'].items():
                with tempfile.TemporaryDirectory() as name:
                    verify(task, group, round_id, metrics, Path(name))


if __name__ == '__main__':
    main()
