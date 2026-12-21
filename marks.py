#!/usr/bin/env python3
"""marks.py PREFIX: synchronized-output begin/end markers per step, and whether each sixel lies inside a pair."""
import json, re, sys
pre = sys.argv[1]
data = open(pre + '.bin', 'rb').read()
d = json.load(open(pre + '.json'))
marks = d['marks']
offs = [m['offset'] for m in marks] + [len(data)]
tok = re.compile(rb'\x1b\[\?2026([hl])|\x1bP[0-9;]*q')
depth = 0; tot = [0, 0, 0, 0]
print('%-18s %6s %6s %8s %8s' % ('step', 'begin', 'end', 'sixels', 'outside'))
for i, m in enumerate(marks):
    b = e = six = out = 0
    for t in tok.finditer(data[offs[i]:offs[i + 1]]):
        if t.group(1) == b'h': b += 1; depth += 1
        elif t.group(1) == b'l': e += 1; depth -= 1
        else:
            six += 1
            if depth <= 0: out += 1
    tot = [tot[0] + b, tot[1] + e, tot[2] + six, tot[3] + out]
    print('%-18s %6d %6d %8d %8d' % (m['label'], b, e, six, out))
print('%-18s %6d %6d %8d %8d   open at end: %d' % ('total', tot[0], tot[1], tot[2], tot[3], depth))
