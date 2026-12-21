#!/usr/bin/env python3
"""countsteps2.py PREFIX GDBLOG LOC,LOC,...: calls of each location per driver step."""
import json, sys, collections
meta = json.load(open(sys.argv[1] + '.json'))
locs = sys.argv[3].split(',')
t0, marks = meta['t0'], meta['marks']
ev = [l.split() for l in open(sys.argv[2])]
w = max(len(l) for l in locs) + 1
print('%-18s' % 'step' + ''.join('%*s' % (w, l) for l in locs))
tot = collections.Counter()
for i in range(len(marks) - 1):
    a, b = t0 + marks[i]['time'], t0 + marks[i + 1]['time']
    c = collections.Counter(n for t, n in ev if a <= float(t) < b)
    tot.update(c)
    print('%-18s' % marks[i]['label'] + ''.join('%*d' % (w, c[l]) for l in locs))
print('%-18s' % 'total' + ''.join('%*d' % (w, tot[l]) for l in locs))
