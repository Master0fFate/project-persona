"""Measure time from task reveal to a frozen submission. Use a fresh directory per run."""
import hashlib
import json
from pathlib import Path
import sys
import time

here = Path(__file__).resolve().parent
stamp = here / 'started.json'
receipt = here / 'receipt.json'
plan = here / 'plan.json'
command = sys.argv[1]
if command == 'start':
    with stamp.open('x') as out:
        json.dump({'start_ns':time.monotonic_ns()}, out)
    print((here/'assignment.txt').read_text())
    print((here/'brief.json').read_text())
elif command == 'finish':
    raw = plan.read_bytes()
    end = time.monotonic_ns()
    record = json.loads(stamp.read_text())
    record['end_ns'] = end
    record['seconds'] = round((end-record['start_ns'])/1e9, 3)
    record['sha256'] = hashlib.sha256(raw).hexdigest()
    with receipt.open('x') as out:
        json.dump(record, out, indent=2)
    print('Recorded.')
else:
    sys.exit('Use start or finish')
