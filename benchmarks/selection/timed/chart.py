"""Draw elapsed selection time and detections, one point per completed submission."""
import argparse
import json
from math import ceil
from xml.sax.saxutils import escape

from prepare import HERE, TASKS
from score import require
from verify import elapsed

OUTPUT = HERE.parents[2] / 'docs' / 'faults-over-time.svg'
SERIES = {'persona': ('Project Persona', '#8DBBFF'), 'standard': ('Standard', '#FFD065')}
BACKGROUND = '#10192D'


def points(rows, arm):
    """Use one common task order. Sum nanoseconds before converting to seconds."""
    ns = caught = 0
    data = [(0, 0)]
    for row in rows:
        entry = row[arm]
        ns += entry['elapsed_ns']
        caught += entry['score']
        data.append((ns / 1e9, caught))
    return data


def graphic(result, release=False):
    if release:
        rows = result['rounds']
        require([row['run'] for row in rows] == [1, 2, 3], 'Different run order')
        title = 'Fault detections over time'
        subtitle = '7 programs  ·  70 checks per run  ·  3 runs'
        note = 'Cumulative detections over three runs of the same 240 faults.'
        unit = 'detections'
    else:
        rows = result['tasks']
        require([row['task'] for row in rows] == list(TASKS), 'Different task order')
        title = 'Faults caught over time'
        subtitle = 'First selection  ·  10 checks per program'
        note = 'Cumulative totals for rail, stock, streaming and water.'
        unit = 'faults'
    traces = {arm: points(rows, arm) for arm in SERIES}
    longest = max(trace[-1][0] for trace in traces.values())
    step = max(5, 5*ceil(longest/25))
    width, height = 1000, 476
    left, right, top, bottom = 73, 713, 101, 380

    def x(seconds):
        return round(left + (right-left)*seconds/(5*step), 2)

    def y(caught):
        return round(bottom - (bottom-top)*caught/result['possible'], 2)

    description = ' '.join(f'{name} caught {traces[arm][-1][1]} faults in {traces[arm][-1][0]:.1f} seconds.'
                           for arm, (name, _) in SERIES.items())
    if release:
        description = ' '.join(f'{name} recorded {traces[arm][-1][1]} detections '
                               f'in {traces[arm][-1][0]:.1f} seconds.' for arm, (name, _) in SERIES.items())
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">',
           f'<title id="title">{title}</title>',
           f'<desc id="description">{escape(description)} {note}</desc>',
           f'<rect width="100%" height="100%" fill="{BACKGROUND}" rx="20"/>',
           '<g font-family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif">']

    def label(px, py, value, size=17, color='#C5D2E8', weight=400, align='start'):
        out.append(f'<text x="{px}" y="{py}" fill="{color}" font-size="{size}" '
                   f'font-weight="{weight}" text-anchor="{align}">{escape(str(value))}</text>')

    label(32, 47, title, 27, '#F5F8FF', 650)
    label(966, 46, subtitle, 18, align='end')
    for count in range(0, result['possible'] + 1, 120 if release else 48):
        py = y(count)
        out.append(f'<path d="M{left} {py}H{right}" stroke="#344561"/>')
        label(left-14, py+6, count, align='end')
    for i in range(6):
        px = x(i*step)
        out.append(f'<path d="M{px} {top}V{bottom}" stroke="#26364F"/>')
        label(px, bottom+30, i*step, align='middle')
    label((left+right)//2, 448, 'Time to choose checks (seconds)', 18, align='middle')
    out.append('<path d="M745 100V380" stroke="#344561"/>')
    for arm, (name, color) in SERIES.items():
        trace = traces[arm]
        coords = ' '.join(f'{x(t)},{y(n)}' for t, n in trace)
        dash = ' stroke-dasharray="8 8"' if arm == 'standard' else ''
        out.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="4" '
                   f'stroke-linejoin="round" stroke-linecap="round"{dash}/>')

        def marker(px, py):
            if arm == 'persona':
                shape = f'circle cx="{px}" cy="{py}" r="7"'
            else:
                shape = f'path d="M{px} {py-9}l9 9-9 9-9-9Z"'
            out.append(f'<{shape} fill="{color}" stroke="{BACKGROUND}" stroke-width="2"/>')

        for seconds, caught in trace[1:]:
            marker(x(seconds), y(caught))
        offset = 127 if arm == 'persona' else 279
        marker(778, offset-6)
        label(796, offset, name, 19, color, 650)
        label(769, offset+43, f'{trace[-1][1]} {unit}', 25 if release else 30, '#F5F8FF', 650)
        label(770, offset+74, f'{trace[-1][0]:.1f} seconds', 20)
    out.append('</g></svg>')
    return '\n'.join(out) + '\n'


def first_selection(archive=HERE):
    result = json.loads((archive / 'results.json').read_text(encoding='utf-8'))['first']
    for task in result['tasks']:
        for arm in SERIES:
            row = task[arm]
            require('error' not in row, 'Invalid submission')
            ns = elapsed(archive / 'submissions' / row['id'])['first']
            require(ns == row['elapsed_ns'] and row['score'] == len(set(row['caught'])), 'Invalid point')
    return result


def whole_release():
    from hashlib import sha256
    root = HERE.parent / 'release'
    result = json.loads((root / 'results.json').read_text(encoding='utf-8'))
    require(result['valid'], 'Invalid submission')
    for run in result['rounds']:
        for arm in SERIES:
            row = run[arm]
            folder = root / 'submissions' / row['id']
            record = json.loads((folder / 'receipt.json').read_text())
            require(sha256((folder / 'selection.json').read_bytes()).hexdigest() == record['sha256'],
                    'Changed selection')
            ns = record['end_ns'] - record['start_ns']
            total = sum(len(set(task['caught'])) for task in row['tasks'].values())
            require(ns == row['elapsed_ns'] and total == row['score'], 'Invalid point')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='fail if the published graph differs')
    run = parser.add_mutually_exclusive_group()
    run.add_argument('--release', action='store_true', help='draw cumulative runs of seven programs')
    run.add_argument('--rerun', action='store_true', help='draw the second four-program trial')
    args = parser.parse_args()
    output = OUTPUT.with_name('release.svg') if args.release else OUTPUT
    if args.rerun:
        output = OUTPUT.with_name('balanced-selection.svg')
    archive = HERE / 'rerun' if args.rerun else HERE
    svg = graphic(whole_release() if args.release else first_selection(archive), args.release)
    if args.check:
        require(output.read_text(encoding='utf-8') == svg, 'Chart differs from results')
    else:
        output.write_text(svg, encoding='utf-8')
