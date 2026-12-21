#!/usr/bin/env python3
"""gsteps.py PREFIX GVIEWLOG: previewer runs and clear-command runs per drive.py step."""
import json, sys, collections
meta = json.load(open(sys.argv[1] + '.json'))
t0, marks = meta['t0'], meta['marks']
ev = [l.split() for l in open(sys.argv[2]) if l.strip()]
print('%-16s %5s %6s' % ('step', 'runs', 'clears'))
tot = collections.Counter()
for i in range(len(marks)):
    a = t0 + marks[i]['time']
    b = t0 + marks[i + 1]['time'] if i + 1 < len(marks) else 1e18
    c = collections.Counter(e[1] for e in ev if a <= float(e[0]) < b)
    tot.update(c)
    print('%-16s %5d %6d' % (marks[i]['label'], c['run'], c['clear']))
print('%-16s %5d %6d' % ('total', tot['run'], tot['clear']))
