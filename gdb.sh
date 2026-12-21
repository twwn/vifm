#!/bin/sh
# gdb.sh ARGS...: vifm build $VARIANT under gdb with the Python script $GDBPY
# (gdbcount.py, gdbtrace.py or gdbtab.py), which logs to $GDBLOG.  Give it to
# drive.py in place of the vifm binary.
. "$(dirname "$0")/env.sh"
b=$(vifm_bin "${VARIANT:?}") || exit 1
export GDBLOG=${GDBLOG:-$OUT/gdb.log}
exec gdb -q -batch -nx -ex 'set pagination off' -ex 'set debuginfod enabled off' \
	-x "${GDBPY:?}" -ex run --args "$b" "$@"
