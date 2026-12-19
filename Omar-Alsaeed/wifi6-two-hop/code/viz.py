"""Static SVG scene views (plan and side) from the channel JSON files. Standard library only."""
import json, sys
from pathlib import Path
COL = dict(concrete='#4d4d4d', brick='#a0522d', plasterboard='#9a9a9a', glass='#2a9d8f', metal='#1f4e9c', wood='#8b6b3a')
def views(rec, axes):
    ia, ib = axes
    sx, sy = rec['size_xyz_m'][ia], rec['size_xyz_m'][ib]
    k = min(520 / sx, 300 / sy); pad = 30
    w, h = sx * k + 2 * pad, sy * k + 2 * pad + 18
    P = lambda p: (pad + p[ia] * k, pad + (sy - p[ib]) * k)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}" font-family="sans-serif" font-size="11">',
         f'<rect width="100%" height="100%" fill="#fff"/><rect x="{pad}" y="{pad}" width="{sx*k:.1f}" height="{sy*k:.1f}" fill="none" stroke="#ccc"/>']
    def draw(objs, imp):
        for ob in objs:
            pts = [P(p) for p in ob['points']]
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            c = '#d62728' if imp else COL[ob['material']]
            if max(xs) - min(xs) < 0.5 or max(ys) - min(ys) < 0.5:
                o.append(f'<line x1="{min(xs):.1f}" y1="{min(ys):.1f}" x2="{max(xs):.1f}" y2="{max(ys):.1f}" stroke="{c}" stroke-width="{3 if imp else 2}"' + (' stroke-dasharray="4 2"' if imp else '') + '/>')
            elif (max(xs) - min(xs)) * (max(ys) - min(ys)) < 0.9 * sx * k * sy * k:
                o.append(f'<rect x="{min(xs):.1f}" y="{min(ys):.1f}" width="{max(xs)-min(xs):.1f}" height="{max(ys)-min(ys):.1f}" fill="{c}" fill-opacity="{0.35 if imp else 0.15}" stroke="{c}"/>')
    draw(rec['reference_objects'], False); draw(rec['impaired_added_objects'], True)
    for n, d in rec['nodes'].items():
        x, y = P(d['position_m'])
        f = '#111' if n in 'SRD' else '#e67e22'
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{f}" stroke="#fff"/><text x="{x+7:.1f}" y="{y-6:.1f}" fill="{f}" font-weight="bold">{n}</text>')
    o.append(f'<text x="{pad}" y="{h-6:.0f}" fill="#444">{"xyz"[ia]} horizontal, {"xyz"[ib]} vertical (m). Red dashed: added in the impaired state. Orange: competing nodes (X,Y visible; H,Z hidden-terminal position).</text></svg>')
    return '\n'.join(o)
def main(d):
    d = Path(d)
    for f in sorted(d.glob('G*_channel.json')):
        rec = json.loads(f.read_text()); n = rec['scene']
        (d / f'{n}_plan.svg').write_text(views(rec, (0, 1)), encoding='utf-8')
        (d / f'{n}_side.svg').write_text(views(rec, (0, 2)), encoding='utf-8')
        print('wrote', n)
if __name__ == '__main__': main(sys.argv[1])
