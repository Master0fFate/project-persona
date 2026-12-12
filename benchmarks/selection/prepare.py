"""Write clean assignment directories using trusted local fixture generators."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from score import TASKS, LARGE_TASKS, ARMS, RUNS, read_pool


def prepare(root, check=False, large=False):
    base = Path(__file__).parent
    if large:
        base = base / "large"
    for task in (LARGE_TASKS if large else TASKS):
        case = base / 'cases' / task
        pool = read_pool(case / 'pool.py')
        bundle = {name:(case / name).read_bytes() for name in ('subject.py', 'brief.md')}
        bundle['pool.json'] = (json.dumps(pool, ensure_ascii=False, indent=2)+'\n').encode()
        digest = sha256(b''.join(bundle.values())).hexdigest()
        print(task, len(pool), digest)
        for arm in ARMS:
            for run in RUNS:
                directory = root / arm / run / task
                if not check:
                    directory.mkdir(parents=True, exist_ok=False)
                for name, data in bundle.items():
                    path = directory / name
                    if check:
                        if path.read_bytes() != data:
                            raise ValueError(f'Input modified in {path}')
                    else:
                        path.write_bytes(data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--check', action='store_true')
    parser.add_argument("--large", action="store_true")
    args = parser.parse_args()
    prepare(args.directory, args.check, args.large)
