#!/bin/sh
# frames-miller.sh VARIANT [ROUNDS]: frame captures in foot, miller view with
# the picture on the right (configs/foot-miller).  Each round: j j j k k k t t
# `:` Esc Ctrl-L.  REGION (grim "x,y wxh") must lie inside the picture.
. "$(dirname "$0")/env.sh"
wayland_env
v=${1:?variant} n=${2:-3}
start_term foot "$v" foot-miller
sleep 3; shot "frames-miller-$v-start"
R=${REGION:-"1075,30 200x200"}
i=0
while [ $i -lt "$n" ]; do
	cap j j; cap j j; cap j j; cap k k; cap k k; cap k k
	cap t t; cap t t; cap ':Esc' : -k Escape; cap Ctrl-L -M ctrl l -m ctrl
	i=$((i+1))
done
shot "frames-miller-$v-end"
kill $TERM_PID; sleep 1
