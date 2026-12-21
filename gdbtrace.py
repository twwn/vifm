"""gdb script: log a backtrace of each call of the functions in $LOCS.

Comma-separated LOCS (default ui_pass_through,wipe_area), DEPTH frames
(default 14), one line per call to $GDBLOG: monotonic time, for ungetch_sp
the key pushed back, and the frames.  Run with gdb.sh (GDBPY=gdbtrace.py).
"""
import gdb, os, time
log = open(os.environ['GDBLOG'], 'w')
DEPTH = int(os.environ.get('DEPTH', '14'))


class BP(gdb.Breakpoint):
    def stop(self):
        frames = []
        f = gdb.newest_frame()
        while f is not None and len(frames) < DEPTH:
            frames.append(f.name() or '?')
            f = f.older()
        arg = ''
        if self.location == 'ungetch_sp':
            try:
                arg = ' ch=%d' % int(gdb.parse_and_eval('$rsi'))
            except Exception:
                arg = ' ?'
        log.write('%.6f%s %s\n' % (time.monotonic(), arg, ' < '.join(frames)))
        log.flush()
        return False


for loc in os.environ.get('LOCS', 'ui_pass_through,wipe_area').split(','):
    BP(loc)
