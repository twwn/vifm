#!/usr/bin/env python3
"""steptime.py PREFIX...: per step of a drive.py recording, the time from the
step's input to the last output of that step (ms), e.g. to time leaving a
dialog in scenario dialogs-big."""
import json, sys
for pre in sys.argv[1:]:
    meta = json.load(open(pre + '.json'))
    marks, chunks = meta['marks'], meta['chunks']
    out = []
    for i in range(len(marks) - 1):
        a, b = marks[i]['time'], marks[i + 1]['time']
        last = [t for t, off, n in chunks if a <= t < b]
        out.append('%s %s' % (marks[i]['label'],
                              '%d ms' % round(1000 * (last[-1] - a)) if last else '-'))
    print('%s: %s' % (pre.split('/')[-1], '; '.join(out)))
