#!/usr/bin/env bash
# Leftover check: after the JDK17 sweep, no sandbox directory created by the
# Java content batch B programs (161..220) may remain in the JVM temp dir.
#
# createTempDirectory appends a random digit suffix, so the pattern is
# /tmp/qfli-<prefix><digits>.
set -u
fail=0
for p in demo atomic copy walk visit mismatch lines buffer raf mmap store; do
  n=$(ls -d /tmp/qfli-"$p"[0-9]* 2>/dev/null | wc -l)
  printf '%-10s leftovers=%s\n' "$p" "$n"
  [ "$n" -eq 0 ] || { ls -d /tmp/qfli-"$p"[0-9]* 2>/dev/null; fail=1; }
done
echo "---"
if [ "$fail" -eq 0 ]; then
  echo "RESULT: no leftovers from batch B programs"
else
  echo "RESULT: LEFTOVERS FOUND"
fi
exit "$fail"
