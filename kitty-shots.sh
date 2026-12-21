#!/bin/sh
# kitty-shots.sh VARIANT 1|2|3: screenshots in kitty, kitty-protocol previews
# (configs/kitty, chafa -f kitty), 1.5 s after each step, to
# $OUT/k[N]-VARIANT-<step>.png:
#   1: quick view, text preview, :view off and on, view mode and back
#   2: view mode, miller view, text in the miller view, nomillerview
#   3: long message, sort dialog, delete confirmation over a quick view
. "$(dirname "$0")/env.sh"
wayland_env
v=${1:?variant} set=${2:?set 1, 2 or 3}
case $set in 1) p=k ;; 2|3) p=k$set ;; *) echo 'set: 1, 2 or 3' >&2; exit 1 ;; esac
start_term kitty "$v" kitty
sleep 3
step() { sleep 1.5; shot "$p-$v-$1"; }
key() { wtype -s 400 "$@"; }
case $set in
1)
	step 0start
	key ':view' -k Return; step 1view
	key j; step 2j
	key G; step 3text
	key ':view' -k Return; step 4viewoff
	key gg; key ':view' -k Return; step 5viewon
	key e; step 6viewmode
	key q; step 7viewmodeq
	;;
2)
	key e; step 1e
	key q; step 2q
	key ':only | set millerview milleroptions=lsize:1,csize:1,rsize:1,rpreview:all' -k Return; step 3miller
	key j; step 4j
	key G; step 5text
	key ':set nomillerview' -k Return; step 6off
	;;
3)
	key ':view' -k Return; step 1view
	key ":echo \"$(seq -s '\n' 1 50)\"" -k Return; step 2msg
	key -k Return; step 3msgclosed
	key ':sort' -k Return; step 4sort
	key -k Escape; step 5sortclosed
	key ':delete' -k Return; step 6confirm
	key -k Escape; step 7
	;;
esac
key ':qa!' -k Return; sleep 1
kill $TERM_PID 2>/dev/null
exit 0
