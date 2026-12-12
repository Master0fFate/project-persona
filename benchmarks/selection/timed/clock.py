"""Measure selection from task reveal. Copy this file into each clean work folder."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent


def record(name, data):
    with (HERE / name).open('x', encoding='utf-8') as out:
        json.dump(data, out, indent=2)
        out.write('\n')


def main(command):
    if command == 'start':
        record('started.json', {'start_ns': time.monotonic_ns()})
        for name in ('assignment.txt', 'brief.md', 'subject.py'):
            print((HERE / name).read_text(encoding='utf-8'))
        return
    start = json.loads((HERE / 'started.json').read_text())['start_ns']
    if command == 'elapsed':
        print(f'{(time.monotonic_ns()-start)/1e9:.1f} seconds since start')
        return
    if command not in ('first', 'review'):
        sys.exit('Use start, elapsed, first or review')
    if command == 'review' and not (HERE / 'first-receipt.json').is_file():
        sys.exit('Record the first set before the review')
    raw = (HERE / f'{command}.json').read_bytes()
    end = time.monotonic_ns()
    record(f'{command}-receipt.json',
           dict(start_ns=start, end_ns=end, sha256=sha256(raw).hexdigest()))
    print(f'{command} recorded at {(end-start)/1e9:.3f} seconds')


if __name__ == '__main__':
    main(sys.argv[1])
