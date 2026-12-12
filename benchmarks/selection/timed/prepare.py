"""Create paired work folders or check them after the trial. Use trusted sources only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from score import ARMS, read_pool, require

TASKS = ('rail', 'stock', 'streaming', 'water')
PHASES = ('first', 'review')
SKILL = HERE.parents[2] / 'skills' / 'project-persona'


def inputs(task):
    base = HERE / 'cases' / task
    bundle = {name: (base / name).read_bytes() for name in ('subject.py', 'brief.md')}
    pool = read_pool(base / 'pool.py')
    require(len(pool) == 1800, f'{task} needs 1800 cases')
    bundle['pool.json'] = (json.dumps(pool, ensure_ascii=False, indent=2) + '\n').encode()
    return bundle


def manifest():
    return {task: {**{name: sha256(raw).hexdigest() for name, raw in inputs(task).items()},
                   'faults.json': sha256((HERE / 'cases' / task / 'faults.json').read_bytes()).hexdigest()}
            for task in TASKS}


def jobs():
    for i, task in enumerate(TASKS):
        for j, arm in enumerate(ARMS if i % 2 == 0 else reversed(ARMS)):
            yield f't{i+1}{j+1}', task, arm


def prepare(root, check=False):
    require(manifest() == json.loads((HERE / 'inputs.json').read_text()), 'Changed benchmark inputs')
    lines = {'standard': 'Use your normal approach without any skills.',
             'persona': 'Use Project Persona in ./skill. You are the assigned test author. Read skill/references/replay.md first.'}
    for key, task, arm in jobs():
        bundle = inputs(task)
        bundle['clock.py'] = (HERE / 'clock.py').read_bytes()
        bundle['assignment.txt'] = (lines[arm] + '\n').encode() + (HERE / 'assignment.txt').read_bytes()
        if arm == 'persona':
            for path in SKILL.rglob('*'):
                if path.is_file() and '__pycache__' not in path.parts:
                    bundle['skill/' + path.relative_to(SKILL).as_posix()] = path.read_bytes()
        folder = root / key
        if not check:
            folder.mkdir(parents=True, exist_ok=False)
        for name, data in bundle.items():
            dest = folder / name
            if not check:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
            require(dest.read_bytes() == data, f'Input mismatch in {dest}')
        print(key, task, arm)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    prepare(args.directory, args.check)
