"""Render the published retest chart from per-defect credits. Standard library only."""
import csv
import json
from itertools import accumulate
from pathlib import Path

HERE = Path(__file__).resolve().parent
with (HERE / 'scores.csv').open(encoding='utf-8') as file:
    rows = list(csv.DictReader(file))
cases = json.loads((HERE / 'rubric.json').read_text(encoding='utf-8'))['cases']
assert [r['case'] for r in rows] == [case[0] for case in cases]
for case, row in zip(cases, rows):
    for group in ('standard', 'persona'):
        credit, found = row[group + '_retest'], row[group + '_found']
        assert len(credit) == len(found) == len(case) - 1 == 3
        assert set(credit + found) <= set('01')
        assert all(a <= b for a, b in zip(credit, found))

def series(group):
    return [0] + list(accumulate(r[group + '_retest'].count('1') for r in rows))

def x(i):
    return 62 + 135 * i

def y(v):
    return 344 - 17 * v

blue, gold = '#81A3FF', '#FFD15B'
standard, persona = series('standard'), series('persona')
out = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="424" viewBox="0 0 1000 424" role="img" aria-labelledby="title description">
<title id="title">Issues with a retest</title>
<rect width="1000" height="424" rx="24" fill="#11192C"/>
<g font-family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" fill="#F6F9FF">
<text x="34" y="46" font-size="24" font-weight="700">Issues with a retest</text>
<text x="965" y="45" font-size="15" text-anchor="end" fill="#B5C1D8">Cumulative count   /   5 cases   /   15 issues</text>''']
out.append(f'<desc id="description">Project Persona {persona}. Standard {standard}. Both start at zero.</desc>')
for v in range(0, 16, 3):
    out.append(f'<path d="M62 {y(v)}H747" stroke="#293750"/><text x="43" y="{y(v)+5}" font-size="15" fill="#B5C1D8" text-anchor="end">{v}</text>')
for i, label in enumerate(['Start'] + [r['case'] for r in rows]):
    out.append(f'<text x="{x(i)}" y="381" fill="#D1DBED" font-size="16" text-anchor="middle">{label}</text>')
for values, color, width, dash in [(persona, blue, 7, ''), (standard, gold, 3, 'stroke-dasharray="7 7"')]:
    points = ' '.join(f'{x(i)},{y(v)}' for i, v in enumerate(values))
    out.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="{width}" {dash} stroke-linejoin="round" stroke-linecap="round"/>')
    for i, v in enumerate(values):
        out.append(f'<circle cx="{x(i)}" cy="{y(v)}" r="{8 if color == blue else 4}" fill="{color}"/>')
for values, color, label in [(persona, blue, 'Project Persona'), (standard, gold, 'Standard')]:
    v = values[-1]
    out.append(f'<text x="764" y="{y(v)+6}" font-size="18" font-weight="600" fill="{color}">{v}  ·  {label}</text>')
out.append('</g></svg>')
(HERE.parent / 'docs' / 'retests.svg').write_text('\n'.join(out)+'\n', encoding='utf-8')
