#!/usr/bin/env python3
"""outbytes.py PREFIX: terminal output per step, sixel and other bytes."""
import json, re, sys
meta = json.load(open(sys.argv[1] + '.json'))
data = open(sys.argv[1] + '.bin', 'rb').read()
marks = meta['marks']
for i in range(len(marks) - 1):
    chunk = data[marks[i]['offset']:marks[i + 1]['offset']]
    six = sum(len(m.group(0)) for m in re.finditer(rb'\x1bP[0-9;]*q.*?\x1b\\', chunk, re.S))
    print('%-22s other %7d  sixel %7d' % (marks[i]['label'], len(chunk) - six, six))
