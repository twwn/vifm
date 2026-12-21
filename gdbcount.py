"""gdb script: log each call of the functions in $LOCS.

Comma-separated LOCS (default update_start,ui_pass_through,wipe_area), one
line per call to $GDBLOG: monotonic time and function.  Run with gdb.sh
(GDBPY=gdbcount.py); countsteps.py sorts the calls into drive.py's steps.
"""
import gdb, os, time
log = open(os.environ['GDBLOG'], 'w')


class BP(gdb.Breakpoint):
    def stop(self):
        log.write('%.6f %s\n' % (time.monotonic(), self.location))
        log.flush()
        return False


for loc in os.environ.get('LOCS', 'update_start,ui_pass_through,wipe_area').split(','):
    BP(loc)
