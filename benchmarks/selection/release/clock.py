"""Measure time from the release brief to the first submitted JSON file."""
import hashlib
import json
from pathlib import Path
import sys
import time

root = Path(__file__).resolve().parent
stamp = root / 'started.json'
command = sys.argv[1]
if command == 'start':
    with stamp.open('x') as out:
        json.dump({'start_ns': time.monotonic_ns()}, out)
    print((root / 'assignment.txt').read_text(encoding='utf-8'))
elif command == 'elapsed':
    start = json.loads(stamp.read_text())['start_ns']
    print(f'{(time.monotonic_ns()-start)/1e9:.1f} seconds since start')
elif command == 'finish':
    raw = (root / 'selection.json').read_bytes()
    end = time.monotonic_ns()
    record = json.loads(stamp.read_text())
    record['end_ns'] = end
    record['sha256'] = hashlib.sha256(raw).hexdigest()
    with (root / 'receipt.json').open('x') as out:
        json.dump(record, out, indent=2)
        out.write('\n')
    print('Recorded.')
else:
    sys.exit('Use start, elapsed or finish')
