#!/usr/bin/env python3
"""Choose regression checks for several trusted Python functions in one run."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

REPLAY = Path(__file__).with_name('replay.py').resolve()


def select(folder, options):
    command = [sys.executable, '-B', str(REPLAY), str(folder / options.module),
               str(folder / 'pool.json'), '--budget', str(options.budget),
               '--timeout', str(options.timeout), '--function', options.function]
    if options.quick:
        command.append('--quick')
    if options.balanced:
        command.append('--balanced')
    if options.risks and (folder / 'risks.json').is_file():
        command.extend(['--risks', str(folder / 'risks.json')])
    keep = folder / 'keep.json'
    if keep.is_file():
        ids = json.loads(keep.read_text(encoding='utf-8'))
        if not isinstance(ids, list) or not all(type(i) is int for i in ids):
            raise ValueError(f'{folder.name}: keep.json must contain integer indices')
        command.extend(['--keep', *map(str, ids)])
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        raise ValueError(f'{folder.name}: {result.stderr.strip()}')
    return json.loads(result.stdout), result.stderr


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='one subfolder per module')
    parser.add_argument('--budget', required=True, type=int, help='checks per module')
    parser.add_argument('--jobs', type=int, default=4, choices=range(1, 9))
    parser.add_argument('--module', default='subject.py')
    parser.add_argument('--function', default='evaluate')
    parser.add_argument('--timeout', type=int, default=120, help='seconds per module')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--quick', action='store_true')
    modes.add_argument('--balanced', action='store_true')
    parser.add_argument('--risks', action='store_true', help='use trusted reviewed risks.json files')
    args = parser.parse_args()
    if Path(args.module).name != args.module or not args.module.endswith('.py'):
        parser.error('Supply a Python filename')
    try:
        folders = sorted(d for d in args.directory.resolve().iterdir()
                         if d.is_dir() and not d.name.startswith('.') and d.name != '__pycache__')
        if not folders:
            parser.error('Expected at least one subfolder')
        for folder in folders:
            for name in ('pool.json', args.module):
                if not (folder / name).is_file():
                    parser.error(f'Missing {folder.name}/{name}')
        picks = {}
        with ThreadPoolExecutor(max_workers=args.jobs) as executor:
            results = executor.map(lambda folder: select(folder, args), folders)
            for folder, (indices, report) in zip(folders, results):
                picks[folder.name] = indices
                print(f'[{folder.name}] {report}', file=sys.stderr, end='')
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(picks, sort_keys=True))


if __name__ == '__main__':
    main()
