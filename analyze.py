#!/usr/bin/env python3
"""Replay a recording from drive.py through pyte and report, per step:

- how many sixel images were sent and how many bytes they took;
- how many cells of the last image were overwritten or erased afterwards;
- whether an image is intact on the screen at the end of the step.

Images are tracked as cell rectangles: chafa (run without a tty) assumes
10x20-pixel cells, so a sixel with raster size W x H covers ceil(W/10) x
ceil(H/20) cells from the cursor position.

analyze.py OUT_PREFIX [OUT_PREFIX...]
"""
import bisect
import json
import math
import os
import re
import sys

import pyte

CELL_W, CELL_H = 10, 20
DCS_RE = re.compile(rb'\x1bP([0-9;]*)q(.*?)\x1b\\', re.S)
RASTER_RE = re.compile(rb'^"(\d+);(\d+);(\d+);(\d+)')


class Stream(pyte.Stream):
    csi = dict(pyte.Stream.csi)
    csi['b'] = 'repeat_last'
    csi['S'] = 'scroll_up'
    events = frozenset(set(pyte.Stream.events) | {'repeat_last', 'scroll_up'})


class Screen(pyte.Screen):
    def __init__(self, cols, rows):
        super().__init__(cols, rows)
        self.images = []  # dicts: x, y, w, h, damaged (set of cells)
        self.last_char = ' '
        self.wipes = 0
        self.events = []

    # --- damage bookkeeping -------------------------------------------------
    def touch(self, cells):
        for img in self.images:
            for (x, y) in cells:
                if img['x'] <= x < img['x'] + img['w'] and \
                        img['y'] <= y < img['y'] + img['h']:
                    if not img['damaged']:
                        self.wipes += 1
                        self.events.append('wipe@%d,%d' % (img['x'], img['y']))
                    img['damaged'].add((x, y))

    def row_cells(self, y, x0, x1):
        return [(x, y) for x in range(max(0, x0), min(self.columns, x1))]

    def add_image(self, w_px, h_px):
        w = math.ceil(w_px / CELL_W)
        h = math.ceil(h_px / CELL_H)
        x, y = self.cursor.x, self.cursor.y
        # An image fully covering an older one replaces it.
        self.images = [i for i in self.images
                       if not (x <= i['x'] and y <= i['y'] and
                               i['x'] + i['w'] <= x + w and
                               i['y'] + i['h'] <= y + h)]
        self.events.append('send@%d,%d' % (x, y))
        self.images.append({'x': x, 'y': y, 'w': w, 'h': h, 'damaged': set()})
        # Like foot with sixel scrolling: cursor ends on the image's last row.
        self.cursor.y = min(self.lines - 1, y + h - 1)

    # --- wrapped pyte operations --------------------------------------------
    def draw(self, data):
        x0, y0 = self.cursor.x, self.cursor.y
        super().draw(data)
        if data:
            self.last_char = data[-1]
        x1, y1 = self.cursor.x, self.cursor.y
        if y1 == y0:
            self.touch(self.row_cells(y0, x0, max(x1, x0 + (1 if data else 0))))
        else:
            cells = self.row_cells(y0, x0, self.columns)
            for y in range(y0 + 1, y1):
                cells += self.row_cells(y, 0, self.columns)
            cells += self.row_cells(y1, 0, x1)
            self.touch(cells)

    def repeat_last(self, count=None, *args, **kwargs):
        self.draw(self.last_char * max(1, count or 1))

    def scroll_up(self, count=None, *args, **kwargs):
        cells = []
        for y in range(self.lines):
            cells += self.row_cells(y, 0, self.columns)
        self.touch(cells)
        for _ in range(max(1, count or 1)):
            pyte.Screen.index(self)

    def erase_characters(self, count=None):
        n = max(1, count or 1)
        self.touch(self.row_cells(self.cursor.y, self.cursor.x,
                                  self.cursor.x + n))
        super().erase_characters(count)

    def erase_in_line(self, how=0, private=False):
        x, y = self.cursor.x, self.cursor.y
        rng = {0: (x, self.columns), 1: (0, x + 1), 2: (0, self.columns)}[how]
        self.touch(self.row_cells(y, *rng))
        super().erase_in_line(how, private)

    def erase_in_display(self, how=0, *args, **kwargs):
        x, y = self.cursor.x, self.cursor.y
        cells = []
        if how == 0:
            cells += self.row_cells(y, x, self.columns)
            for yy in range(y + 1, self.lines):
                cells += self.row_cells(yy, 0, self.columns)
        elif how == 1:
            for yy in range(0, y):
                cells += self.row_cells(yy, 0, self.columns)
            cells += self.row_cells(y, 0, x + 1)
        else:
            for yy in range(self.lines):
                cells += self.row_cells(yy, 0, self.columns)
        self.touch(cells)
        super().erase_in_display(how, *args, **kwargs)

    def _rows_from_cursor(self):
        top, bottom = (self.margins or pyte.screens.Margins(0, self.lines - 1))
        cells = []
        for y in range(self.cursor.y, bottom + 1):
            cells += self.row_cells(y, 0, self.columns)
        return cells

    def insert_lines(self, count=None):
        self.touch(self._rows_from_cursor())
        super().insert_lines(count)

    def delete_lines(self, count=None):
        self.touch(self._rows_from_cursor())
        super().delete_lines(count)

    def insert_characters(self, count=None):
        self.touch(self.row_cells(self.cursor.y, self.cursor.x, self.columns))
        super().insert_characters(count)

    def delete_characters(self, count=None):
        self.touch(self.row_cells(self.cursor.y, self.cursor.x, self.columns))
        super().delete_characters(count)

    def index(self):
        top, bottom = (self.margins or pyte.screens.Margins(0, self.lines - 1))
        if self.cursor.y == bottom:
            cells = []
            for y in range(top, bottom + 1):
                cells += self.row_cells(y, 0, self.columns)
            self.touch(cells)
        super().index()

    def resize(self, lines=None, columns=None):
        super().resize(lines, columns)
        self.images = []


def analyze(prefix):
    meta = json.load(open(prefix + '.json'))
    data = open(prefix + '.bin', 'rb').read()
    screen = Screen(meta['cols'], meta['rows'])
    stream = Stream(screen)

    marks = meta['marks']
    chunks = meta.get('chunks', [])
    starts = [c[1] for c in chunks]

    def when(off):
        i = bisect.bisect_right(starts, off) - 1
        return chunks[i][0] if i >= 0 else 0.0
    print('==', os.path.basename(prefix))
    print('%-18s %6s %9s %6s %s' % ('step', 'sixels', 'bytes', 'wipes',
                                    'image at end'))
    totals = [0, 0, 0]
    for i in range(len(marks) - 1):
        m, nxt = marks[i], marks[i + 1]
        if 'size' in m:
            screen.resize(m['size'][1], m['size'][0])
        chunk = data[m['offset']:nxt['offset']]
        nsix = nbytes = 0
        times = []
        screen.wipes = 0
        screen.events = []
        pos = 0
        for dcs in DCS_RE.finditer(chunk):
            stream.feed(chunk[pos:dcs.start()].decode('utf-8', 'replace'))
            pos = dcs.end()
            r = RASTER_RE.match(dcs.group(2))
            nsix += 1
            times.append(int(1000 * (when(m['offset'] + dcs.start()) - m['time'])))
            nbytes += len(dcs.group(0))
            if r:
                screen.add_image(int(r.group(3)), int(r.group(4)))
        stream.feed(chunk[pos:].decode('utf-8', 'replace'))
        totals[0] += nsix
        totals[1] += nbytes
        totals[2] += screen.wipes
        if VERBOSE and len(screen.images) > 1:
            state = ' | '.join('%d,%d %s' % (i['x'], i['y'], 'intact' if not i['damaged'] else 'DAMAGED') for i in screen.images)
            print('%-18s %6d %9d %6d %s  [%s]' % (m['label'], nsix, nbytes, screen.wipes, state, ' '.join(screen.events)))
            continue
        if screen.images:
            img = screen.images[-1]
            dmg = len(img['damaged'])
            state = '%dx%d at %d,%d, %s' % (
                img['w'], img['h'], img['x'], img['y'],
                'intact' if dmg == 0 else
                '%d of %d cells overwritten' % (dmg, img['w'] * img['h']))
        else:
            dmg = 0
            state = 'none'
        print('%-18s %6d %9d %6d %s%s' % (m['label'], nsix, nbytes, screen.wipes, state,
              ('  sent at +' + ','.join(map(str, times)) + ' ms') if times else ''))
    print('%-18s %6d %9d %6d' % ('total', totals[0], totals[1], totals[2]))


VERBOSE = False
if __name__ == '__main__':
    if sys.argv[1] == '-v':
        VERBOSE = True
        del sys.argv[1]
    for p in sys.argv[1:]:
        analyze(p)
