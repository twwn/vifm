# Settings and helpers, sourced by the shell scripts here.  Override any of
# the variables in the environment.
#
#   MEASURE_WORK  where builds, test files and output go (default: ./work)
#   BUILDS        one vifm build per variant: $BUILDS/<variant>/src/vifm
#   FILES         test files (mkfiles.sh makes them), GIFS and BIG likewise
#   OUT           recordings, logs and screenshots

MEASURE_DIR=$(cd "$(dirname "$0")" && pwd)
: "${MEASURE_WORK:=$MEASURE_DIR/work}"
: "${BUILDS:=$MEASURE_WORK/builds}"
: "${FILES:=$MEASURE_WORK/data/files}"
: "${GIFS:=$MEASURE_WORK/data/gif}"
: "${BIG:=$MEASURE_WORK/data/big}"
: "${OUT:=$MEASURE_WORK/out}"
# drive.py changes directory before starting vifm: make the paths absolute
abs() { case $1 in /*) echo "$1" ;; *) echo "$PWD/$1" ;; esac; }
MEASURE_WORK=$(abs "$MEASURE_WORK") BUILDS=$(abs "$BUILDS") FILES=$(abs "$FILES")
GIFS=$(abs "$GIFS") BIG=$(abs "$BIG") OUT=$(abs "$OUT")
export MEASURE_DIR MEASURE_WORK BUILDS FILES GIFS BIG OUT
# vifm skips a viewer whose command it can't find, and it doesn't expand
# variables for that check: configs name gview.sh and streamsix without a path
PATH=$MEASURE_DIR:$PATH
export PATH
mkdir -p "$OUT"

# vifm_bin VARIANT: path of the vifm binary of a build.
vifm_bin() {
	b=$BUILDS/$1/src/vifm
	[ -x "$b" ] || { echo "no build $b (see build.sh)" >&2; exit 1; }
	echo "$b"
}

# cfgdir NAME: fresh copy of configs/NAME for XDG_CONFIG_HOME, one per
# process, since vifm writes into its config directory and runs can overlap.
cfgdir() {
	[ -d "$MEASURE_DIR/configs/$1" ] || { echo "no config $1" >&2; exit 1; }
	d=$MEASURE_WORK/configs/$1-$$
	rm -rf "$d"
	mkdir -p "$MEASURE_WORK/configs"
	cp -r "$MEASURE_DIR/configs/$1" "$d"
	echo "$d"
}

# wayland_env: point grim, wtype, foot and kitty at the headless sway of
# sway.sh, never at a live session.
wayland_env() {
	export XDG_RUNTIME_DIR=$MEASURE_WORK/rt SWAYSOCK=$MEASURE_WORK/sway.sock
	WAYLAND_DISPLAY=$(ls "$XDG_RUNTIME_DIR" 2>/dev/null | grep -E '^wayland-[0-9]+$' | head -n 1)
	[ -n "$WAYLAND_DISPLAY" ] || { echo 'no headless sway, run sway.sh start' >&2; exit 1; }
	export WAYLAND_DISPLAY
	unset DISPLAY
}

# start_term foot|kitty VARIANT CONFIG: a terminal window running vifm on
# $FILES; sets TERM_PID.
start_term() {
	case $1 in
		foot) set -- "$2" "$3" foot -o main.font=monospace:size=11 ;;
		kitty) set -- "$2" "$3" kitty --config NONE -o linux_display_server=wayland -o font_size=11 ;;
	esac
	v=$1 c=$2
	shift 2
	setsid "$@" "$MEASURE_DIR/vifm-in.sh" "$v" "$c" >"$OUT/term.log" 2>&1 </dev/null &
	TERM_PID=$!
}

# cap LABEL KEYARGS... (or LABEL --run COMMAND...): frame capture of region
# $R around one key press, prints the summary; waits $GAP seconds after it.
cap() {
	label=$1
	shift
	printf '%-8s %s\n' "$label" "$(python3 -I "$MEASURE_DIR/cap.py" "$R" 70 "$@" | tail -n 1)"
	sleep "${GAP:-0.5}"
}

# shot NAME: screenshot of the whole output at half size.
shot() {
	grim -s 0.5 "$OUT/$1.png"
}
