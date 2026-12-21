#!/bin/sh
# frames-resize.sh VARIANT [ROUNDS]: frame captures around resizes of foot
# (resolution of the headless output 1600x900 <-> 1500x900), quick view on
# b.png (configs/default).
. "$(dirname "$0")/env.sh"
wayland_env
v=${1:?variant} n=${2:-3}
start_term foot "$v" default
sleep 3; wtype -s 400 ':view'; wtype -s 400 -k Return; sleep 1.5; wtype -s 400 j; sleep 2
shot "frames-resize-$v-start"
R=${REGION:-"900,100 200x200"} GAP=1
i=0
while [ $i -lt "$n" ]; do
	cap 1500 --run swaymsg -q output HEADLESS-1 resolution 1500x900
	cap 1600 --run swaymsg -q output HEADLESS-1 resolution 1600x900
	i=$((i+1))
done
swaymsg -q output HEADLESS-1 resolution 1600x900
shot "frames-resize-$v-end"
kill $TERM_PID; sleep 1
