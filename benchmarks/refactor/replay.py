"""Cross-check each original suite using Python's unmodified unittest result object."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
RUN = """
import json,sys,unittest
sys.path.insert(0,'.')
import test_subject
report = unittest.TestResult()
unittest.defaultTestLoader.loadTestsFromModule(test_subject).run(report)
print(json.dumps([report.testsRun,len(report.failures),len(report.errors),
                  sorted({line.strip().split(':')[0] for _,e in report.errors
                          for line in e.strip().splitlines()[-1:]})]))
"""


def replay(item):
    test_dir, source, edit = item
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        path = Path(folder)
        for f in test_dir.iterdir():
            if f.suffix in ('.py','.json'):
                shutil.copyfile(f, path / f.name)
        if edit:
            source = source.replace(edit['old'], edit['new'], 1)
        (path/'subject.py').write_text(source, encoding='utf-8')
        raw = subprocess.check_output([sys.executable,'-I','-B','-S','-c',RUN],
                                      cwd=path, timeout=30)
        tests, failed, errors, kinds = json.loads(raw)
        if not tests:
            raise ValueError('No tests')
        return dict(failures=failed, errors=errors, error_types=kinds)


def main():
    report = json.loads((ROOT/'results.json').read_text(encoding='utf-8'))
    totals = {}
    with ThreadPoolExecutor(max_workers=4) as executor:
        for sample in report['samples']:
            name = sample['task']
            location = Path(sample['arm']) / str(sample['round']) / name
            test_dir = ROOT/'submissions'/location
            case = ROOT/'cases'/name
            source = (case/'subject.py').read_text(encoding='utf-8')
            changes = json.loads((case/'faults.json').read_text(encoding='utf-8'))
            rows = list(executor.map(replay, [(test_dir, source, edit) for edit in [None, *changes]]))
            if rows[0]['errors'] or rows[0]['failures']:
                raise ValueError(f'Failed clean run in {location}')
            codes = {fault['id']: row for fault,row in zip(changes,rows[1:])}
            ids = [fid for fid,row in codes.items() if not row['errors'] and row['failures']]
            if ids != sample['caught']:
                raise ValueError(f'Disagreement in {location}')
            print(location, len(ids), 'confirmed', sum(bool(r['failures']) for r in rows),
                  'had assertions', sum(bool(r['errors']) for r in rows), 'had errors', flush=True)
            totals[location.as_posix()] = codes
    (ROOT/'unittest.json').write_text(json.dumps(totals, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
