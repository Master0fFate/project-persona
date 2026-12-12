"""Development replay. Keep the two original dispatch submissions unchanged on disk."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
from score import execute, read_task, submission

ROOT = Path(__file__).resolve().parent


def checked_fields(text):
    """Use a unique sentinel in equality checks so absent fields fail the comparison."""
    lines = []
    for line in text.splitlines(keepends=True):
        if 'self.assertEqual(' in line:
            line = re.sub(r'\[("[a-z_]+")\]', r'.get(\1, object())', line)
        lines.append(line)
    return ''.join(lines)


def main():
    with ThreadPoolExecutor(max_workers=4) as pool:
        source, domain, changes = read_task(ROOT/'cases/dispatch', pool)
        for rep in ('1','2'):
            path = ROOT/'submissions/persona'/rep/'dispatch'
            _, _, files = submission(path)
            before = files['test_subject.py'].decode()
            after = checked_fields(before)
            if before == after:
                raise ValueError('Expected field checks to repair')
            files['test_subject.py'] = after.encode()
            if execute(source, {'domain': domain}, files)['status'] != 'pass':
                raise ValueError('The baseline must pass')
            jobs = [pool.submit(execute, code, {'domain':domain}, files) for code in changes.values()]
            detections = sum(job.result()['status'] == 'assertion' for job in jobs)
            print(f'Development replay of dispatch {rep}: {detections}/{len(jobs)} assertion failures with no errors')


if __name__ == '__main__':
    main()
