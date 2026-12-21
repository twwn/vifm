"""gdb script: return values of the cache checks (is_cache_valid,
is_miller_graphics_kept), the kind of each update_start() and who invalidates
graphics, to $GDBLOG.  Run with gdb.sh (GDBPY=gdbtab.py).
"""
import gdb, os, time
log = open(os.environ['GDBLOG'], 'w')
class Fin(gdb.FinishBreakpoint):
    def __init__(self, name):
        super().__init__(gdb.newest_frame(), internal=True)
        self.name = name
    def stop(self):
        log.write('%.6f %s -> %s\n' % (time.monotonic(), self.name, self.return_value)); log.flush()
        return False
    def out_of_scope(self):
        pass
class BP(gdb.Breakpoint):
    def stop(self):
        loc = self.location
        if loc == 'update_start':
            log.write('%.6f update_start kind=%s\n' % (time.monotonic(), gdb.parse_and_eval('update_kind'))); log.flush()
        elif loc in ('qv_graphics_lost', 'invalidate_graphics', 'update_cache'):
            f = gdb.newest_frame().older(); names = []
            while f is not None and len(names) < 6:
                names.append(f.name() or '?'); f = f.older()
            log.write('%.6f %s < %s\n' % (time.monotonic(), loc, ' < '.join(names))); log.flush()
        else:
            Fin(loc)
        return False
for loc in ('update_start', 'is_miller_graphics_kept', 'is_cache_valid', 'qv_graphics_lost', 'invalidate_graphics', 'update_cache'):
    BP(loc)
