#!/bin/sh
# build.sh VARIANT REF: build vifm at REF into $BUILDS/VARIANT
#
# REF is anything git understands in the clone: origin/master, a branch of
# the fork such as fork/sync-graphics-preview, or a commit.  Uses the clone in
# $VIFM_REPO if set (REF must exist there), otherwise keeps a bare clone of
# github.com/vifm/vifm with github.com/twwn/vifm as remote "fork" in
# $MEASURE_WORK/vifm.git.  Builds with CFLAGS='-g -O0' (gdb.sh needs the
# symbols); CHECK=1 also runs `make check`.
. "$(dirname "$0")/env.sh"
v=${1:?variant} ref=${2:?ref}
repo=${VIFM_REPO:-$MEASURE_WORK/vifm.git}
if [ -z "$VIFM_REPO" ]; then
	if [ ! -d "$repo" ]; then
		git init -q --bare "$repo"
		git -C "$repo" remote add origin https://github.com/vifm/vifm.git
		git -C "$repo" remote add fork https://github.com/twwn/vifm.git
	fi
	git -C "$repo" fetch -q origin && git -C "$repo" fetch -q fork || exit 1
fi
dir=$BUILDS/$v
if [ -d "$dir" ]; then
	git -C "$repo" worktree remove --force "$dir" 2>/dev/null || rm -rf "$dir"
	git -C "$repo" worktree prune
fi
mkdir -p "$BUILDS"
git -C "$repo" worktree add -q --detach "$dir" "$ref" || exit 1
cd "$dir" || exit 1
sh scripts/fix-timestamps >/dev/null 2>&1
./configure CFLAGS='-g -O0' >configure.log 2>&1 || { echo "configure failed, see $dir/configure.log" >&2; exit 1; }
make -j"$(nproc)" -C src >make.log 2>&1 || { echo "make failed, see $dir/make.log" >&2; exit 1; }
if [ -n "$CHECK" ]; then
	make -j"$(nproc)" check >check.log 2>&1 || { echo "make check failed, see $dir/check.log" >&2; exit 1; }
fi
echo "$v: $(git rev-parse --short HEAD) $dir/src/vifm"
