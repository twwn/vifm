#!/usr/bin/env python3
"""Run vifm in a pty, feed it scripted input and record its output.

drive.py VIFM_BINARY CONFIG_DIR START_DIR SCENARIO OUT_PREFIX

Writes OUT_PREFIX.bin (raw output) and OUT_PREFIX.json (screen size and the
byte offset and time of every step).
"""
import fcntl
import json
import os
import pty
import select
import signal
import struct
import sys
import termios
import time

COLS, ROWS = 160, 45

ESC = '\x1b'
SCENARIOS = {
    'resize-modes': [
        ('start', None, 3.0),
        ('view-on', ':view\r', 2.0),
        ('j b.png', 'j', 2.0),
        ('menu :history', ':history\r', 1.5),
        ('menu shrink 120x30', ('resize', 120, 30), 1.5),
        ('menu shrink 100x20', ('resize', 100, 20), 1.5),
        ('menu grow 160x45', ('resize', COLS, ROWS), 1.5),
        ('menu closed', '\x1b', 1.5),
        ('sort dialog', 'o', 1.5),
        ('sort shrink 120x30', ('resize', 120, 30), 1.5),
        ('sort grow', ('resize', COLS, ROWS), 1.5),
        ('sort closed', '\x1b', 1.5),
        ('cmdline :abc', ':abc', 1.0),
        ('cmd shrink 100x25', ('resize', 100, 25), 1.5),
        ('cmd grow', ('resize', COLS, ROWS), 1.5),
        ('cmdline Esc', '\x1b', 1.5),
        ('e view mode', 'e', 1.5),
        ('view shrink 120x30', ('resize', 120, 30), 1.5),
        ('view grow', ('resize', COLS, ROWS), 1.5),
        ('view q', 'q', 1.5),
        ('msg :echo', ':echo "a\\nb\\nc\\nd"\r', 1.5),
        ('msg shrink 120x30', ('resize', 120, 30), 1.5),
        ('msg grow', ('resize', COLS, ROWS), 1.5),
        ('msg Enter', '\r', 1.5),
        ('quit', ':qa!\r', 1.0),
    ],
    'resize': [
        ('start', None, 3.0),
        ('view-on', ':view\r', 2.5),
        ('j b.png', 'j', 2.5),
        ('resize 150', ('resize', 150, ROWS), 2.0),
        ('resize 160', ('resize', COLS, ROWS), 2.0),
        ('resize 160x40', ('resize', COLS, 40), 2.0),
        ('resize back', ('resize', COLS, ROWS), 2.0),
        ('quit', ':qa!\r', 1.0),
    ],
    'gif-miller': [
        ('start', None, 3.0),
        ('only+miller (a.jpg)', ':only | set millerview milleroptions=lsize:1,csize:1,rsize:1,rpreview:all\r', 3.0),
        ('j anim.gif', 'j', 3.0),
        ('k a.jpg', 'k', 3.0),
        ('quit', ':qa!\r', 1.0),
    ],
    'gif': [
        ('start', None, 3.0),
        ('view-on (a.jpg)', ':view\r', 5.0),
        ('j anim.gif', 'j', 2.0),
        ('k a.jpg', 'k', 5.0),
        ('quit', ':qa!\r', 1.0),
    ],
    'tabs-qv': [
        ('start', None, 3.0),
        ('view-on', ':view\r', 2.5),
        ('j b.png', 'j', 2.5),
        ('tabnew', ':tabnew\r', 2.0),
        ('gt (back)', 'gt', 2.0),
        ('gt (new)', 'gt', 2.0),
        ('gt (back) 2', 'gt', 2.0),
        ('tabclose (other)', ':tabclose\r', 2.0),
        ('pane tabs', ':set tabscope=pane | tabnew\r', 2.0),
        ('gt (pane)', 'gt', 2.0),
        ('gt (pane) 2', 'gt', 2.0),
        ('tabclose (pane)', ':tabclose\r', 2.0),
        ('quit', ':qa!\r', 1.0),
    ],
    'tabs-miller': [
        ('start', None, 3.0),
        ('only+miller', ':only | set millerview milleroptions=lsize:1,csize:1,rsize:1,rpreview:all\r', 2.5),
        ('j b.png', 'j', 2.5),
        ('tabnew', ':tabnew\r', 2.0),
        ('gt (back)', 'gt', 2.0),
        ('gt (new)', 'gt', 2.0),
        ('gt (back) 2', 'gt', 2.0),
        ('tabclose (other)', ':tabclose\r', 2.0),
        ('pane tabs', ':set tabscope=pane | tabnew\r', 2.0),
        ('gt (pane)', 'gt', 2.0),
        ('gt (pane) 2', 'gt', 2.0),
        ('tabclose (pane)', ':tabclose\r', 2.0),
        ('quit', ':qa!\r', 1.0),
    ],
    'dialogs-big': [
        ('start', None, 6.0),
        ('sort dialog', ':sort\r', 2.0),
        ('sort Esc', ESC, 3.0),
        ('sort dialog 2', ':sort\r', 2.0),
        ('sort Esc 2', ESC, 3.0),
        ('change dialog', ':change\r', 2.0),
        ('change Esc', ESC, 3.0),
        ('quit', ':qa!\r', 1.0),
    ],
    'dialogs': [
        ('start', None, 3.0),
        ('view-on', ':view\r', 2.5),
        ('j b.png', 'j', 2.5),
        ('sort dialog', ':sort\r', 1.5),
        ('sort Esc', ESC, 1.5),
        ('sort dialog 2', ':sort\r', 1.5),
        ('sort Enter', '\r', 1.5),
        ('change dialog', ':change\r', 1.5),
        ('change Esc', ESC, 1.5),
        ('t select', 't', 1.0),
        ('sort dialog sel', ':sort\r', 1.5),
        ('sort Esc sel', ESC, 1.5),
        ('t select 2', 't', 1.0),
        ('change dialog sel', ':change\r', 1.5),
        ('change Esc sel', ESC, 1.5),
        ('quit', ':qa!\r', 1.0),
    ],
    'dialogs-miller': [
        ('start', None, 3.0),
        ('only+miller', ':only | set millerview milleroptions=lsize:1,csize:1,rsize:1,rpreview:all\r', 2.5),
        ('j b.png', 'j', 2.5),
        ('sort dialog', ':sort\r', 1.5),
        ('sort Esc', ESC, 1.5),
        ('sort dialog 2', ':sort\r', 1.5),
        ('sort Enter', '\r', 1.5),
        ('change dialog', ':change\r', 1.5),
        ('change Esc', ESC, 1.5),
        ('quit', ':qa!\r', 1.0),
    ],
    'viewmode-qv': [
        ('start', None, 3.0),
        ('view-on', ':view\r', 2.5),
        ('j b.png', 'j', 2.5),
        ('S-Tab (view mode)', ESC + '[Z', 2.0),
        ('j', 'j', 1.5),
        ('/zzz not found', '/zzz\r', 1.5),
        ('Ctrl-L', '\x0c', 1.5),
        ('resize 150', ('resize', 150, ROWS), 2.0),
        ('resize 160', ('resize', COLS, ROWS), 2.0),
        ('q', 'q', 1.5),
        ('quit', ':qa!\r', 1.0),
    ],
    'viewmode2': [
        ('start', None, 3.0),
        ('j b.png', 'j', 2.5),
        ('e (view mode)', 'e', 2.5),
        ('/zzz not found', '/zzz\r', 1.5),
        ('resize 150', ('resize', 150, ROWS), 2.0),
        ('resize 160', ('resize', COLS, ROWS), 2.0),
        ('resize 160x40', ('resize', COLS, 40), 2.0),
        ('resize back', ('resize', COLS, ROWS), 2.0),
        ('q', 'q', 1.5),
        ('quit', ':qa!\r', 1.0),
    ],
    'viewmode': [
        ('start', None, 3.0),
        ('j b.png', 'j', 2.5),
        ('e (view mode)', 'e', 2.5),
        ('j', 'j', 1.5),
        ('k', 'k', 1.5),
        ('Ctrl-D', '\x04', 1.5),
        ('G', 'G', 1.5),
        ('gg', 'gg', 1.5),
        ('/x search', '/x\r', 1.5),
        ('r (redraw)', 'r', 1.5),
        ('Ctrl-L', '\x0c', 1.5),
        ('resize 150', ('resize', 150, ROWS), 2.0),
        ('resize 160', ('resize', COLS, ROWS), 2.0),
        ('q', 'q', 1.5),
        ('quit', ':qa!\r', 1.0),
    ],
    'load': [
        ('start', None, 3.0),
        ('view-on', ':view\r', 2.5),
        ('j b.png', 'j', 3.0),
        ('j big.png', 'j', 4.0),
        ('j c.png', 'j', 3.0),
        ('quit', ':qa!\r', 1.0),
    ],
    'load-miller': [
        ('start', None, 3.0),
        ('only+miller', ':only | set millerview milleroptions=lsize:1,csize:1,rsize:1,rpreview:all\r', 2.5),
        ('j b.png', 'j', 3.0),
        ('j big.png', 'j', 4.0),
        ('j c.png', 'j', 3.0),
        ('quit', ':qa!\r', 1.0),
    ],
    'miller2': [
        ('start', None, 3.0),
        ('miller both', ':windo set millerview milleroptions=lsize:1,csize:1,rsize:1,rpreview:all\r', 2.5),
        ('j b.png', 'j', 2.5),
        ('Tab', '\t', 2.0),
        ('j other b.png', 'j', 2.5),
        ('Tab back', '\t', 2.0),
        ('Tab again', '\t', 2.0),
        ('Ctrl-L', '\x0c', 1.5),
        ('k', 'k', 2.5),
        ('quit', ':qa!\r', 1.0),
    ],
    # (label, input or ('resize', cols, rows), seconds to wait afterwards)
    'qv': [
        ('start', None, 3.0),
        ('view-on', ':view\r', 2.5),
        ('j b.png', 'j', 2.5),
        ('j big.png', 'j', 4.0),
        ('cmdline : Esc', ':' + ESC, 1.5),
        ('Ctrl-L', '\x0c', 1.5),
        ('t (select)', 't', 1.5),
        ('menu :version', ':version\r', 1.0),
        ('menu closed', ESC, 1.5),
        ('sort dialog', ':sort\r', 1.0),
        ('sort closed', ESC, 1.5),
        ('resize 150', ('resize', 150, ROWS), 2.0),
        ('resize 160', ('resize', COLS, ROWS), 2.0),
        ('shell :!true', ':!true\r', 2.0),
        ('long message', ':echo "' + '\\n'.join(str(i) for i in range(1, 40)) + '"\r', 1.0),
        ('message closed', '\r', 1.5),
        ('suggest z', 'z', 1.0),
        ('suggest closed', ESC, 1.5),
        ('tabnew', ':tabnew\r', 1.5),
        ('tab back', 'gt', 1.5),
        ('tabclose', ':tabclose\r', 1.5),
        ('k b.png', 'k', 2.5),
        ('k a.jpg', 'k', 2.5),
        ('quit', ':qa!\r', 1.0),
    ],
    'miller': [
        ('start', None, 3.0),
        ('only+miller', ':only | set millerview milleroptions=lsize:1,csize:1,rsize:1,rpreview:all\r', 2.5),
        ('j b.png', 'j', 2.5),
        ('j big.png', 'j', 4.0),
        ('cmdline : Esc', ':' + ESC, 1.5),
        ('Ctrl-L', '\x0c', 1.5),
        ('t (select)', 't', 1.5),
        ('menu :version', ':version\r', 1.0),
        ('menu closed', ESC, 1.5),
        ('sort dialog', ':sort\r', 1.0),
        ('sort closed', ESC, 1.5),
        ('resize 150', ('resize', 150, ROWS), 2.0),
        ('resize 160', ('resize', COLS, ROWS), 2.0),
        ('shell :!true', ':!true\r', 2.0),
        ('long message', ':echo "' + '\\n'.join(str(i) for i in range(1, 40)) + '"\r', 1.0),
        ('message closed', '\r', 1.5),
        ('suggest z', 'z', 1.0),
        ('suggest closed', ESC, 1.5),
        ('tabnew', ':tabnew\r', 1.5),
        ('tab back', 'gt', 1.5),
        ('tabclose', ':tabclose\r', 1.5),
        ('k b.png', 'k', 2.5),
        ('k a.jpg', 'k', 2.5),
        ('quit', ':qa!\r', 1.0),
    ],
}


def set_size(fd, cols, rows):
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', rows, cols, 0, 0))


def main():
    binary, cfgdir, startdir, scenario, prefix = sys.argv[1:6]
    steps = SCENARIOS[scenario]

    pid, fd = pty.fork()
    if pid == 0:
        env = dict(os.environ)
        for k in ('WAYLAND_DISPLAY', 'DISPLAY', 'TMUX', 'STY'):
            env.pop(k, None)
        env.update(TERM='foot', XDG_CONFIG_HOME=cfgdir,
                   VIFM=os.path.join(cfgdir, 'vifm'),
                   MYVIFMRC=os.path.join(cfgdir, 'vifm', 'vifmrc'))
        os.chdir(startdir)
        os.execve(binary, [binary, startdir, startdir], env)

    set_size(fd, COLS, ROWS)
    os.kill(pid, signal.SIGWINCH)

    out = bytearray()
    marks = []
    chunks = []
    t0 = time.monotonic()

    def pump(seconds):
        end = time.monotonic() + seconds
        while True:
            left = end - time.monotonic()
            if left <= 0:
                return True
            r, _, _ = select.select([fd], [], [], left)
            if r:
                try:
                    data = os.read(fd, 65536)
                except OSError:
                    return False
                if not data:
                    return False
                chunks.append([time.monotonic() - t0, len(out), len(data)])
                out.extend(data)

    alive = True
    for label, inp, wait in steps:
        marks.append({'label': label, 'offset': len(out),
                      'time': time.monotonic() - t0})
        if not alive:
            break
        if isinstance(inp, tuple):
            _, cols, rows = inp
            set_size(fd, cols, rows)
            os.kill(pid, signal.SIGWINCH)
            marks[-1]['size'] = [cols, rows]
        elif inp:
            os.write(fd, inp.encode())
        alive = pump(wait)

    marks.append({'label': 'end', 'offset': len(out),
                  'time': time.monotonic() - t0})
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        os.waitpid(pid, 0)
    except ChildProcessError:
        pass

    with open(prefix + '.bin', 'wb') as f:
        f.write(out)
    with open(prefix + '.json', 'w') as f:
        json.dump({'cols': COLS, 'rows': ROWS, 't0': t0, 'marks': marks, 'chunks': chunks}, f, indent=1)


if __name__ == '__main__':
    main()
