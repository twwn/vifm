#!/bin/sh
# count.sh VARIANT CONFIG SCENARIO [LOCS]: a pty recording under gdb, then
# sixels (analyze.py) and calls of the functions in LOCS (comma-separated,
# default update_start,ui_pass_through,wipe_area) per step, side by side.
# Output in $OUT/c-VARIANT-SCENARIO-CONFIG.*
. "$(dirname "$0")/env.sh"
v=${1:?variant} c=${2:?config} sc=${3:?scenario}
L=${4:-update_start,ui_pass_through,wipe_area}
vifm_bin "$v" >/dev/null || exit 1
files=$FILES
case $sc in gif*) c=gif files=$GIFS ;; dialogs-big) files=$BIG ;; esac
P=$OUT/c-$v-$sc-$c
GDBPY=$MEASURE_DIR/gdbcount.py GDBLOG=$P.gdb LOCS=$L VARIANT=$v \
	python3 -I "$MEASURE_DIR/drive.py" "$MEASURE_DIR/gdb.sh" "$(cfgdir "$c")" "$files" "$sc" "$P" >"$P.log" 2>&1
python3 -I "$MEASURE_DIR/analyze.py" "$P" >"$P.a.txt" 2>&1
python3 -I "$MEASURE_DIR/countsteps.py" "$P" "$P.gdb" "$L" >"$P.c.txt" 2>&1
# analyze.py: name line, then step, sixels, bytes, wipes in the first 42 columns
tail -n +2 "$P.a.txt" | cut -c1-42 | paste -d' ' - "$P.c.txt"
