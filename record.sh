#!/bin/sh
# record.sh VARIANT CONFIG [SCENARIO...]: pty recordings of build VARIANT with
# configs/CONFIG (default: every scenario but dialogs-big), each analyzed
# with analyze.py into $OUT/VARIANT-SCENARIO-CONFIG.a.txt.  The gif scenarios
# always use configs/gif and $GIFS, dialogs-big uses $BIG.
. "$(dirname "$0")/env.sh"
v=${1:?variant} c=${2:?config}
shift 2
[ $# -gt 0 ] || set -- qv miller miller2 viewmode viewmode2 viewmode-qv resize \
	resize-modes tabs-qv tabs-miller dialogs dialogs-miller gif gif-miller \
	load load-miller
b=$(vifm_bin "$v") || exit 1
for sc; do
	cf=$c files=$FILES
	case $sc in
		gif*) cf=gif files=$GIFS ;;
		dialogs-big) files=$BIG ;;
	esac
	P=$OUT/$v-$sc-$cf
	python3 -I "$MEASURE_DIR/drive.py" "$b" "$(cfgdir "$cf")" "$files" "$sc" "$P" >"$P.log" 2>&1
	python3 -I "$MEASURE_DIR/analyze.py" "$P" >"$P.a.txt" 2>&1
	printf '%-28s %s\n' "$v-$sc-$cf" "$(tail -n 1 "$P.a.txt")"
done
