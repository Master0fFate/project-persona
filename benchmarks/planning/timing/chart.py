"""Generate the README graphic from verified timing receipts and independently scored plans."""
from itertools import accumulate
from math import ceil
from verify import HERE, combined

data = combined()
if not data['passed']:
    raise SystemExit('Coverage or budget mismatch. Do not compare timings at equal coverage.')

def times(group):
    elapsed = [row['seconds'] for row in data['observations'][group]]
    return [0, *accumulate(a+b for a,b in zip(elapsed[:4], elapsed[4:]))]

regular, persona = times('baseline'), times('persona')
step = ceil(max(regular[-1], persona[-1])/20)*5

def x(i):
    return 80 + 167*i

def y(v):
    return round(330 - 240*v/(step*4), 2)

out = ['''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="424" viewBox="0 0 1000 424" role="img" aria-labelledby="title description">
<title id="title">QA planning time · Two runs per task</title>''',
       f'<desc id="description">Cumulative seconds, lower is better. Standard {regular[-1]:.1f} seconds. Project Persona {persona[-1]:.1f} seconds.</desc>',
       '''<rect width="1000" height="424" rx="22" fill="#10192D"/>
<g font-family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif">
<text x="35" y="46" font-size="24" font-weight="650" fill="#F6F9FF">QA planning time · Two runs per task</text>
<text x="965" y="45" font-size="16" text-anchor="end" fill="#C5CFE3">Cumulative seconds  ·  Lower is better</text>''']
for v in range(0,4*step+1,step):
    out.append(f'<path d="M80 {y(v)}H756" stroke="#293750"/><text x="58" y="{y(v)+5}" font-size="16" fill="#B5C1D8" text-anchor="end">{v}</text>')
for i, label in enumerate(['Start','Classroom','Field app','Hotel','Media']):
    out.append(f'<text x="{x(i)}" y="373" fill="#D1DBED" font-size="17" text-anchor="middle">{label}</text>')
for durations, color, label, pattern in [(regular,'#FFD05F','Standard','stroke-dasharray="7 9"'),(persona,'#84ACFF','Project Persona','')]:
    points = ' '.join(f'{x(i)},{y(v)}' for i,v in enumerate(durations))
    out.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="4" {pattern} stroke-linejoin="round" stroke-linecap="round"/>')
    for i, v in enumerate(durations):
        out.append(f'<circle cx="{x(i)}" cy="{y(v)}" r="6" fill="{color}" stroke="#10192D" stroke-width="2"/>')
    end = y(durations[-1])
    out.append(f'<text x="780" y="{end-4}" font-size="18" fill="{color}" font-weight="600">{label}</text>')
    out.append(f'<text x="780" y="{end+26}" font-size="27" fill="#F6F9FF" font-weight="650">{durations[-1]:.1f} s</text>')
out.append('</g></svg>')
(HERE.parents[2]/'docs'/'planning-time.svg').write_text('\n'.join(out)+'\n', encoding='utf-8')
