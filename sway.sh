#!/bin/sh
# sway.sh start|stop: a headless sway (1600x900, no borders) of its own for
# the frame captures and screenshots, never the live session
. "$(dirname "$0")/env.sh"
W=$MEASURE_WORK
case $1 in
start)
	mkdir -p "$W/rt" && chmod 700 "$W/rt"
	printf 'output HEADLESS-1 resolution 1600x900\ndefault_border none\n' >"$W/sway.conf"
	env -u WAYLAND_DISPLAY -u DISPLAY -u SWAYSOCK XDG_RUNTIME_DIR="$W/rt" \
		WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=pixman \
		SWAYSOCK="$W/sway.sock" setsid sway -c "$W/sway.conf" >"$W/sway.log" 2>&1 </dev/null &
	echo $! >"$W/sway.pid"
	i=0
	while [ $i -lt 50 ] && ! ls "$W/rt" | grep -qE '^wayland-[0-9]+$'; do sleep 0.1; i=$((i+1)); done
	ls "$W/rt" | grep -E '^wayland-[0-9]+$' || { echo "sway didn't start, see $W/sway.log" >&2; exit 1; }
	;;
stop)
	[ -f "$W/sway.pid" ] && kill "$(cat "$W/sway.pid")" && rm -f "$W/sway.pid"
	;;
*)
	echo 'usage: sway.sh start|stop' >&2; exit 1 ;;
esac
