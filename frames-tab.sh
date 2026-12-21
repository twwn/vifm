#!/bin/sh
# frames-tab.sh VARIANT [ROUNDS]: frame captures around Tab with a miller
# view in both panes (configs/foot-miller2); each capture watches the picture
# of the pane that loses or gains focus.
. "$(dirname "$0")/env.sh"
wayland_env
v=${1:?variant} n=${2:-3}
start_term foot "$v" foot-miller2
sleep 3; wtype -s 400 j; sleep 2.5
LEFT=${LEFT:-"600,40 150x120"} RIGHT=${RIGHT:-"1360,40 150x100"} GAP=1
i=0
while [ $i -lt "$n" ]; do
	R=$LEFT; cap Tab-L -k Tab
	R=$RIGHT; cap Tab-R -k Tab
	R=$RIGHT; cap Tab-R -k Tab
	R=$LEFT; cap Tab-L -k Tab
	i=$((i+1))
done
kill $TERM_PID; sleep 1
