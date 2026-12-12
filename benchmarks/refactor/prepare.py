"""Only hand a participant the three public input files."""
import argparse
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASKS = ('credits', 'dispatch', 'encoding')
FILES = ('subject.py', 'brief.md', 'domain.json')


def prepare(root, check=False):
    for task in TASKS:
        case = HERE / 'cases' / task
        bundle = {name:(case / name).read_bytes() for name in FILES}
        print(task, sha256(b''.join(bundle.values())).hexdigest())
        for arm in ('standard', 'persona'):
            for run in ('1', '2'):
                folder = root / arm / run / task
                if not check:
                    folder.mkdir(parents=True, exist_ok=False)
                for name, data in bundle.items():
                    path = folder / name
                    if check:
                        if path.read_bytes() != data:
                            raise ValueError(f'Input modified in {path}')
                    else:
                        path.write_bytes(data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    prepare(args.directory, args.check)
