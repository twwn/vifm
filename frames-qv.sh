#!/bin/sh
# frames-qv.sh VARIANT [ROUNDS]: frame captures in foot with quick view
# (configs/default), same keys as frames-miller.sh.
. "$(dirname "$0")/env.sh"
wayland_env
v=${1:?variant} n=${2:-3}
start_term foot "$v" default
sleep 3; wtype -s 400 ":view" -k Return; sleep 2; shot "frames-qv-$v-start"
R=${REGION:-"1300,40 200x150"}
i=0
while [ $i -lt "$n" ]; do
	cap j j; cap j j; cap j j; cap k k; cap k k; cap k k
	cap t t; cap t t; cap ':Esc' : -k Escape; cap Ctrl-L -M ctrl l -m ctrl
	i=$((i+1))
done
shot "frames-qv-$v-end"
kill $TERM_PID; sleep 1
