#!/bin/sh
# frames-viewmode.sh VARIANT [ROUNDS]: frame captures in view mode (`e` on
# b.png, configs/default).  Each round: j k j k Ctrl-D gg.
. "$(dirname "$0")/env.sh"
wayland_env
v=${1:?variant} n=${2:-3}
start_term foot "$v" default
sleep 3; wtype -s 400 j; sleep 1.5; wtype -s 400 e; sleep 2
shot "frames-viewmode-$v-start"
R=${REGION:-"100,100 200x200"}
i=0
while [ $i -lt "$n" ]; do
	cap j j; cap k k; cap j j; cap k k; cap Ctrl-D -M ctrl d -m ctrl; cap gg g g
	i=$((i+1))
done
shot "frames-viewmode-$v-end"
kill $TERM_PID; sleep 1
