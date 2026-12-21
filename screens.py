#!/usr/bin/env python3
"""screens.py PREFIX_A PREFIX_B: compare the screen text at the end of each step."""
import importlib.util, json, os, sys
spec = importlib.util.spec_from_file_location(
    'an', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'analyze.py'))
an = importlib.util.module_from_spec(spec)
spec.loader.exec_module(an)


def screens(prefix):
    meta = json.load(open(prefix + '.json'))
    data = open(prefix + '.bin', 'rb').read()
    scr = an.Screen(meta['cols'], meta['rows'])
    st = an.Stream(scr)
    marks = meta['marks']
    out = []
    for i in range(len(marks) - 1):
        m, n = marks[i], marks[i + 1]
        if 'size' in m:
            scr.resize(m['size'][1], m['size'][0])
        chunk = data[m['offset']:n['offset']]
        pos = 0
        for d in an.DCS_RE.finditer(chunk):
            st.feed(chunk[pos:d.start()].decode('utf-8', 'replace'))
            pos = d.end()
            r = an.RASTER_RE.match(d.group(2))
            if r:
                scr.add_image(int(r.group(3)), int(r.group(4)))
        st.feed(chunk[pos:].decode('utf-8', 'replace'))
        out.append((m['label'], list(scr.display)))
    return out


a, b = screens(sys.argv[1]), screens(sys.argv[2])
for (la, da), (lb, db) in zip(a, b):
    diff = [i for i, (x, y) in enumerate(zip(da, db)) if x != y]
    print('%-22s %s' % (la, 'same' if not diff and len(da) == len(db)
                        else 'differs in rows %s' % diff[:8]))
