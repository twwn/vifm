#!/bin/sh
# vifm-in.sh VARIANT CONFIG: vifm build VARIANT on $FILES in both panes, with
# configs/CONFIG (what start_term runs inside foot or kitty)
. "$(dirname "$0")/env.sh"
b=$(vifm_bin "$1") || exit 1
c=$(cfgdir "$2") || exit 1
export XDG_CONFIG_HOME=$c VIFM=$c/vifm MYVIFMRC=$c/vifm/vifmrc
cd "$FILES" && exec "$b" "$FILES" "$FILES"
