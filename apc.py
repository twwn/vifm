#!/usr/bin/env python3
"""apc.py PREFIX...: kitty graphics commands per step: images sent (a=T) and deletes (a=d)."""
import json, re, sys
cols = []
for pre in sys.argv[1:]:
    data = open(pre + '.bin', 'rb').read()
    d = json.load(open(pre + '.json'))
    marks = d['marks']
    offs = [m[1] if isinstance(m, list) else m['offset'] for m in marks] + [len(data)]
    names = [m[0] if isinstance(m, list) else m['label'] for m in marks]
    rows = []
    for i, n in enumerate(names):
        seg = data[offs[i]:offs[i + 1]]
        t = len(re.findall(rb'\x1b_G[^;\x1b]*a=T', seg))
        dl = seg.count(b'\x1b_Ga=d')
        rows.append((n, t, dl))
    cols.append((pre.split('/')[-1], rows))
names = [r[0] for r in cols[0][1]]
print('%-16s' % 'step' + ''.join('%22s' % c[0] for c in cols))
print('%-16s' % '' + ''.join('%22s' % 'images/deletes' for c in cols))
for i, n in enumerate(names):
    print('%-16s' % n + ''.join('%22s' % ('%d/%d' % c[1][i][1:]) for c in cols))
print('%-16s' % 'total' + ''.join('%22s' % ('%d/%d' % (sum(r[1] for r in c[1]), sum(r[2] for r in c[1]))) for c in cols))
