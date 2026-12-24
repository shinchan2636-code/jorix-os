#!/bin/bash
# Prints results and small screenshots to the log, then fails if any check failed.
# Usage: tests/show-results.sh serial.log...
echo "===== TEST RESULTS ====="
grep -ah 'JORIX-TEST' "$@" || echo "no test output on the serial port"
echo "===== SCREENSHOTS ====="
for f in shots/*.ppm; do
  [ -f "$f" ] || continue
  echo "=====BEGIN $f====="; convert "$f" -resize 900x -quality 50 jpg:- | base64 -w 0; echo; echo "=====END $f====="
done
for log in "$@"; do
  grep -aq 'JORIX-TEST: DONE' "$log" || { echo "$log: the test did not finish"; exit 1; }
done
if grep -ahq 'JORIX-TEST: FAIL' "$@"; then echo "at least one check failed"; exit 1; fi
