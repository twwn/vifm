# Measurements for the vifm preview PRs

This branch isn't meant for merging. It holds the scripts and raw results behind the numbers in these PRs to vifm/vifm (branches of github.com/twwn/vifm):

| Branch | What it measures |
|---|---|
| `sync-graphics-preview` | blank frames in foot with and without synchronized output |
| `pass-through-previews` | sixels sent and pictures wiped, blank frames |
| `redundant-redraws` | sixels sent, full redraws, time to leave a dialog, blank frames on resize |
| `kitty-clear-unix` | leftover kitty images (screenshots), deletes sent |

All numbers were taken on Linux in December 2026, on master 9cfa1e7.

## Requirements

- For the pty recordings, no display is needed. You need:
  - vifm's build dependencies;
  - Python 3 with [pyte](https://github.com/selectel/pyte);
  - chafa;
  - ImageMagick 7 (only for `mkfiles.sh`);
  - the `foot` terminfo entry (it's in ncurses), because the recordings run with `TERM=foot`;
  - gdb, for `count.sh`.
- The frame captures and screenshots also need sway, foot, kitty, grim and wtype. The scripts start a headless sway of their own and never touch a running session.

Versions used: chafa 1.18.3, pyte 0.8.2, ncurses 6.6, gdb 18.1, sway 1.12, foot 1.29.0, kitty 0.51.1, grim 1.5.0, wtype 0.4, ImageMagick 7.1.2.

Everything goes into `work/`. Set `MEASURE_WORK` to change that; `env.sh` lists the other variables.

## Quick start

```sh
./build.sh base origin/master              # clones vifm and the fork into work/vifm.git
./build.sh pt fork/pass-through-previews   # or: VIFM_REPO=~/src/vifm ./build.sh pt <ref>
./mkfiles.sh                               # test images in work/data
./record.sh base default qv miller         # pty recordings, analyzed
./record.sh pt default qv miller
python3 analyze.py work/out/base-qv-default
python3 screens.py work/out/base-qv-default work/out/pt-qv-default
```

`record.sh` prints the totals of each run: sixels sent, sixel bytes, and wipes (how often an intact picture got erased). `analyze.py` prints the same per step.

Builds use `CFLAGS='-g -O0'`, since gdb needs the symbols. `CHECK=1 ./build.sh ...` also runs `make check`. On master, one test fails if the build path matches `/a.c/`, for example "scratch"; the branch `fix-select-test-path` fixes that.

## Reproducing the PR tables

The variant names below are labels for `build.sh`:

| Variant | Ref |
|---|---|
| `base` | `origin/master` |
| `sync` | `fork/sync-graphics-preview` |
| `pt` | `fork/pass-through-previews` |
| `rr` | `fork/redundant-redraws` |
| `kitty` | `fork/kitty-clear-unix` |

In the PR-level result files, `prA` is `pt` and `prB` is `rr`.

### pty tables (pass-through-previews, redundant-redraws)

```sh
for v in base pt rr; do ./record.sh $v default; done
```

| PR table row | Scenario | Raw results |
|---|---|---|
| Quick view, long scenario / Long scenario, quick view | `qv` | `results/prs/a-*-qv.txt` |
| Miller view, same / Long scenario, miller view | `miller` | `results/prs/a-*-miller.txt` |
| Miller in both panes, Tab switching | `miller2` | `results/prs/a-*-miller2.txt` |
| View mode: scroll, search, `r`, Ctrl-L, resize | `viewmode` | `results/prs/a-*-viewmode.txt` |
| View mode, search, four resizes | `viewmode2` | `results/prs/a-*-viewmode2.txt` |
| View mode from quick view, Ctrl-L, two resizes | `viewmode-qv` | `results/prs/a-*-viewmode-qv.txt` |
| Resizing (quick view) | `resize` | `results/prs/a-*-resize.txt` |
| Resizing in menu, dialog, cmdline, view mode, message | `resize-modes` | `results/prs/a-*-resize-modes.txt` |
| Tabs, miller view | `tabs-miller` | `results/prs/a-*-tabs-miller.txt` |
| Sort/change dialogs, quick / miller view | `dialogs`, `dialogs-miller` | `results/prs/a-*-dialogs*.txt` |
| Animated GIF, quick / miller view (step `j anim.gif`) | `gif`, `gif-miller` | `results/prs/a-*-gif*.txt` |

Sixel and wipe counts don't depend on the images. Byte counts do: `mkfiles.sh` makes the same pixels on every run, but the results were taken with unseeded images, so your byte counts will differ a little.

The PRs make further claims, each checked as follows:

- **Screen text equal to master's.** Run `python3 screens.py work/out/base-qv-default work/out/pt-qv-default`, and the same for every scenario. The only expected difference is the build version in the `:version` menu.
- **Attributes on `Win`/`OtherWin`/`AuxWin`.** Run `./record.sh <variant> attrs qv miller miller2`. Results: `results/keep-on-redraw/a-*-cfg3.txt`.
- **Kitty protocol, 39 → 16 images.** Run `./record.sh <variant> kitty qv`, then `python3 apc.py work/out/base-qv-kitty work/out/pt-qv-kitty`. Results: `results/kitty-clear/apc-qv.txt` (master) and `results/prs/apc-qv.txt` (`prA`).
- **Calls per step.** This covers redundant-redraws' full redraws on resize, sixels on leaving a dialog, `gt` and `:tabclose`.
  - Run `./count.sh <variant> default resize`, or the same with `dialogs`, `dialogs-miller`, `tabs-miller` or `tabs-qv`.
  - It prints, per step, the sixels sent and the calls of `update_start` (one per full redraw), `ui_pass_through` and `wipe_area`.
  - Results: `results/resize/redraw-counts.txt`, `results/dialogs/c-*.txt`, `results/tabs/c-*.txt`.
- **Leaving the sort dialog in 50 000 files.** Run `./record.sh <variant> default dialogs-big`, then `python3 steptime.py work/out/<variant>-dialogs-big-default`. Results: `results/dialogs/big-dir-timing.txt`. Those were taken with the files on tmpfs.

### Frame captures in foot (sync-graphics-preview, pass-through-previews, redundant-redraws)

```sh
./sway.sh start
./frames-miller.sh base > fm-base-1.txt   # 3 rounds; run each twice
./frames-miller.sh sync > fm-sync-1.txt
./sway.sh stop
```

Each line of output is one key press:

- `cap.py` takes about 70 screenshots of a region inside the picture with grim, over about 1.1 s around the key press.
- A screenshot counts as blank when the region's mean brightness is at most 40, i.e. foot's background.
- In the tables, n/N counts the key presses where `blank_runs` or `blank_frames` is above 0.
- A move (`j`, `k`) to another picture can legitimately blank once, between the old picture going and the new one arriving.

| PR table | Script | Raw results |
|---|---|---|
| sync: miller view | `frames-miller.sh` | `results/sync-master/sm-*.txt` |
| sync: quick view | `frames-qv.sh` | `results/sync-master/sq-*.txt` |
| pass-through: `t`, Ctrl-L in miller view | `frames-miller.sh` | `results/prs/fs-*.txt` |
| pass-through: Tab, miller in both panes (commit 4 vs 3) | `frames-tab.sh` | `results/keep-on-redraw/fm2-*.txt` |
| pass-through: scrolling in view mode (commit 2) | `frames-viewmode.sh` | `results/view-mode/framesv-*.txt` |
| redundant-redraws: resizing with quick view | `frames-resize.sh` | `results/resize/framesr-*.txt` |

Build names in these results:

| Name | Build |
|---|---|
| `stack` | all five branches merged |
| `skip`, `keep` | commits 3 and 4 of pass-through-previews |
| `view` | commit 2 of pass-through-previews |
| `resize` | commit 1 of redundant-redraws |

Each of `skip`, `keep`, `view` and `resize` was applied on master.

Caveats:

- The regions assume the 1600×900 headless output and foot with `monospace:size=11`, which was Noto Sans Mono here. If your font differs, check the `*-start.png` screenshot in `work/out` and set `REGION`; for `frames-tab.sh`, set `LEFT` and `RIGHT`.
- The captures depend on timing: how fast grim is, and when foot renders. Expect counts near those in the PRs, not the same ones. The differences between master and the branches held over two runs each.

The synchronized-output markers can also be checked in the pty recordings. `python3 marks.py work/out/sync-qv-default` prints, per step, the begin and end markers, whether they pair up, and how many sixels went out outside a pair. Results: `results/sync-master/marks-*.txt`.

### Kitty screenshots (kitty-clear-unix)

```sh
./sway.sh start
for s in 1 2 3; do ./kitty-shots.sh base $s; ./kitty-shots.sh kitty $s; done
./sway.sh stop
montage work/out/k-base-*.png -tile 4x -geometry +4+4 k-base-grid.png   # optional
```

A leftover image shows as a picture over a text preview, the file list, a message or a dialog. Results: `results/kitty-clear/*-grid.png`.

To count the deletes sent, run `./record.sh <variant> kitty qv` for both variants, then `python3 apc.py work/out/base-qv-kitty work/out/kitty-qv-kitty`. Results: `results/kitty-clear/apc-qv.txt`. With the sixel config, no kitty commands go out (`results/kitty-clear/sixel-runs.txt`).

## Scripts

- `build.sh VARIANT REF`: a worktree of vifm at REF, built in `work/builds/VARIANT`.
- `mkfiles.sh`: the test files:
  - `work/data/files`: a.jpg, b.png, big.png, c.png, t.txt;
  - `work/data/gif`: a.jpg, and anim.gif with 10 frames;
  - `work/data/big`: 50 000 empty files.
- `drive.py VIFM CONFIGDIR FILESDIR SCENARIO PREFIX`:
  - runs vifm in a 160×45 pty;
  - sends the keys or resizes of a scenario (see `SCENARIOS` at the top);
  - records the output to `PREFIX.bin` and the step marks to `PREFIX.json`.
- `record.sh VARIANT CONFIG [SCENARIO...]`: `drive.py` plus `analyze.py` for each scenario.
- `analyze.py PREFIX`: replays a recording through pyte. Prints, per step, the sixels sent, their bytes, the wipes (an intact picture erased) and the state of the last picture.
- `screens.py PREFIX_A PREFIX_B`: compares the screen text at the end of every step.
- `marks.py PREFIX`: synchronized-output markers per step.
- `apc.py PREFIX...`: kitty graphics commands per step (images sent, deletes).
- `outbytes.py PREFIX`: terminal output per step, as sixel and other bytes.
- `steptime.py PREFIX...`: time from a step's input to its last output.
- `count.sh VARIANT CONFIG SCENARIO [LOCS]`: a recording under gdb (`gdb.sh` with `gdbcount.py`), with the calls of the functions in LOCS per step (`countsteps.py`).
- `gdb.sh`: runs build `$VARIANT` under gdb with the Python script `$GDBPY`. Give it to `drive.py` in place of the vifm binary. Scripts for `$GDBPY`:
  - `gdbcount.py`: calls of `$LOCS`;
  - `gdbtrace.py`: backtraces of `$LOCS`, used to find out who draws;
  - `gdbtab.py`: results of the cache checks.
- `gview.sh` with `gsteps.py`: a fake `%px %py` previewer that logs its runs, and a count of those runs per step. Used with `configs/graphical` and `configs/graphical-text`; results in `results/graphical-view-mode`.
- `streamsix W H FILE`: a previewer that writes chafa's sixels in 16 KB pieces every 20 ms (`configs/stream`).
- `sway.sh start|stop`, `vifm-in.sh`, `cap.py`, `frames-*.sh`, `kitty-shots.sh`: frame captures and screenshots, described above.

Configs (`configs/<name>/vifm/vifmrc`, all with `graphicsdelay:0`):

- `default`: chafa sixel previewer.
- `attrs`: the same, with attributes on `Win`, `OtherWin` and `AuxWin`.
- `foot-miller`, `foot-miller2`: a miller view in one pane, or in both.
- `kitty`: chafa with the kitty protocol.
- `gif`: chafa with animation for `*.gif`.
- `graphical`, `graphical-text`: `gview.sh`.
- `stream`: `streamsix`.

## Results

`results/<name>/` holds the output behind each change. Some directories have a NOTE.

- `prs`: master vs pass-through-previews (`prA`) vs redundant-redraws (`prB`).
- `sync-master`: sync-graphics-preview.
- `kitty-clear`: kitty-clear-unix.
- `rerun`: the main checks rerun with these scripts on the pushed branches; all pty totals match.
- Per commit, each on master. These were taken on the single patches that the PR commits were made from.
  - `no-partial-redraws`: pass-through commit 1.
  - `view-mode`: pass-through commit 2.
  - `skip-unchanged`: pass-through commit 3 (`fix`).
  - `keep-on-redraw`: pass-through commit 4.
  - `resize`: redundant-redraws commit 1.
  - `view-mode-redraw`: redundant-redraws commit 2.
  - `dialogs`: redundant-redraws commit 3.
  - `tabs`: redundant-redraws commit 4.
  - `graphical-view-mode`: a check of `%px %py` previews that led to no change.

In the results, the paths of the recordings are shortened to file names.
