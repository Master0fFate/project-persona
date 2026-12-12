"""Draw the cumulative number of undetected changes from both rounds."""
from itertools import accumulate
import argparse
import json
from math import ceil
from pathlib import Path

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--large", action="store_true")
if parser.parse_args().large:
    folder, output = HERE/"large", "large-misses.svg"
    tasks = {"parcels":"Parcels", "print":"Print jobs", "rental":"Rentals"}
else:
    folder, output = HERE, "faults-missed.svg"
    tasks = {"returns":"Returns", "queue":"Job queue", "transit":"Transit", "booking":"Booking"}
data = json.loads((folder / "results.json").read_text(encoding="utf-8"))
per_round = data["runs"]["standard"]["1"]["possible"]


def missed(group):
    agg = data['aggregate'][group]
    if agg['invalid']:
        raise ValueError('Check invalid selections before charting.')
    values = [2 * len(data['tasks'][t]['faults']) - agg['by_task'][t] for t in tasks]
    assert sum(values) == agg['possible'] - agg['score']
    return [0, *accumulate(values)]


a, b = missed('standard'), missed('persona')
step = max(1, ceil(max(a[-1], b[-1]) / 4))


def x(i):
    return 80 + round(668*i/len(tasks))


def y(v):
    return round(330 - 240*v/(step*4), 2)


out = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="424" viewBox="0 0 1000 424" role="img" aria-labelledby="title description">
<title id="title">Faults missed with ten checks per task</title>''',
       f'<desc id="description">Cumulative misses over two rounds of {per_round} faults. Standard {a[-1]}. Project Persona {b[-1]}. Lower is better.</desc>',
       '''<rect width="1000" height="424" rx="22" fill="#10192D"/>
<g font-family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif">
<text x="35" y="46" font-size="24" font-weight="650" fill="#F6F9FF">Faults missed with ten checks per task</text>
<text x="965" y="45" font-size="16" text-anchor="end" fill="#C5CFE3">Cumulative misses  ·  Two rounds</text>''']
for v in range(0, 4*step+1, step):
    out.append(f'<path d="M80 {y(v)}H756" stroke="#293750"/><text x="58" y="{y(v)+5}" font-size="16" fill="#B5C1D8" text-anchor="end">{v}</text>')
for i, label in enumerate(['Start', *tasks.values()]):
    out.append(f'<text x="{x(i)}" y="373" fill="#D1DBED" font-size="17" text-anchor="middle">{label}</text>')
for values, color, label, pattern in [(b,'#84ACFF','Project Persona',''), (a,'#FFD05F','Standard','stroke-dasharray="7 9"')]:
    points = ' '.join(f'{x(i)},{y(v)}' for i,v in enumerate(values))
    out.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="4" {pattern} stroke-linejoin="round" stroke-linecap="round"/>')
    for i, v in enumerate(values):
        out.append(f'<circle cx="{x(i)}" cy="{y(v)}" r="6" fill="{color}" stroke="#10192D" stroke-width="2"/>')
    end = y(values[-1])
    if abs(y(a[-1]) - y(b[-1])) < 57:
        end += 60 - abs(y(a[-1]) - y(b[-1])) if (a[-1] >= b[-1]) == (values is b) else 0
    out.append(f'<text x="780" y="{end-4}" font-size="18" fill="{color}" font-weight="600">{label}</text>')
    out.append(f'<text x="780" y="{end+26}" font-size="25" fill="#F6F9FF" font-weight="650">{values[-1]} missed</text>')
out.append('</g></svg>')
(HERE.parents[1] / 'docs' / output).write_text('\n'.join(out)+'\n', encoding='utf-8')
