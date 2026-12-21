#!/bin/sh
# gview.sh LINES FILE X Y W H: fake %px %py previewer for configs/graphical
# and configs/graphical-text; logs each run (monotonic clock) to
# $MEASURE_WORK/gview.log, where those configs' clear command logs too, and
# prints LINES lines of text.  gsteps.py sorts the log into drive.py's steps.
echo "$(python3 -I -c 'import time; print(time.monotonic())') run $2 $3 $4 $5 $6" >>"$MEASURE_WORK/gview.log"
i=0; while [ $i -lt "$1" ]; do echo "line $i of $2"; i=$((i+1)); done
