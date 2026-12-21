#!/usr/bin/env python3
"""Capture frames of a screen region with grim around one key press.

cap.py REGION FRAMES KEYARGS...
cap.py REGION FRAMES --run COMMAND...

REGION is grim's "x,y wxh".  KEYARGS are passed to wtype; with --run,
COMMAND (e.g. a swaymsg resize) runs instead and times are relative to its
start.  Grabs FRAMES frames as fast as grim allows.  Prints one line per
frame: milliseconds since the key press and the mean brightness (0-255) of the
region, then a summary: frames that are blank (close to the background) after
the region showed an image for the first time after the key press.
"""
import subprocess
import sys
import threading
import time

region, nframes = sys.argv[1], int(sys.argv[2])
keyargs = sys.argv[3:]
run_cmd = keyargs[:1] == ['--run']

BLANK = 40.0  # foot's default background is #242424, mean 36


def mean(ppm):
    # P6\n<w> <h>\n255\n<data>
    parts = ppm.split(b'\n', 3)
    if len(parts) < 4 or not parts[3]:
        return None  # grim failed, e.g. while the output changes its mode
    data = parts[3]
    return sum(data) / len(data)


frames = []
t_key = [None]


def press():
    time.sleep(0.3)
    if run_cmd:
        t_key[0] = time.monotonic()
        subprocess.run(keyargs[1:])
        return
    # wtype -s 400: give the compositor time to take wtype's keymap, otherwise
    # the key can get lost.  The key goes out about 400 ms after the start.
    t_key[0] = time.monotonic() + 0.4
    subprocess.run(['wtype', '-s', '400'] + keyargs)


th = threading.Thread(target=press)
th.start()
for _ in range(nframes):
    t = time.monotonic()
    ppm = subprocess.run(['grim', '-g', region, '-t', 'ppm', '-'],
                         capture_output=True).stdout
    frames.append((t, mean(ppm)))
th.join()

# Count runs of blank frames after the key press: a move to another picture
# should give one (old picture gone, new one not drawn yet), a key that doesn't
# change the picture none; every extra run is a blink.
runs = 0
blank_frames = 0
prev_blank = False
failed = sum(1 for t, m in frames if m is None)
frames = [(t, m) for t, m in frames if m is not None]
before = frames[0][1]
for t, m in frames:
    ms = int(1000 * (t - t_key[0]))
    is_blank = m <= BLANK
    if ms >= 0:
        if is_blank:
            blank_frames += 1
            if not prev_blank:
                runs += 1
        prev_blank = is_blank
    else:
        prev_blank = is_blank
print('frames:', ' '.join('%+d:%.0f' % (int(1000 * (t - t_key[0])), m)
                          for t, m in frames))
print('summary: before=%.1f after=%.1f blank_runs=%d blank_frames=%d '
      'failed=%d frames=%d span=%dms' % (before, frames[-1][1], runs,
                                         blank_frames, failed, len(frames),
                               int(1000 * (frames[-1][0] - frames[0][0]))))
