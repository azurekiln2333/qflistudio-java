#!/usr/bin/env bash
# Locale/time-zone determinism matrix for Java content batch B (161..220).
#
# A phone or a differently configured JVM may run with another default locale,
# a non-UTC time zone, or a non-UTF-8 default charset. Every authored program
# must still print byte-identical stdout. This script recompiles nothing: it
# reuses the classes produced by run_j17_io_time.sh and re-runs each program
# under several locale/time-zone combinations, diffing against expected.txt.
#
# Usage (inside WSL distro qfli-java-build, after run_j17_io_time.sh):
#   bash run_j17_io_time_locale_matrix.sh <emit-dir>
set -u

JDK=/usr/lib/jvm/java-17-openjdk-amd64
JAVA="$JDK/bin/java"
EMIT=${1:?emit dir required}

VARIANTS=(
  "-Duser.language=en -Duser.country=US -Duser.timezone=UTC"
  "-Duser.language=zh -Duser.country=CN -Duser.timezone=Asia/Shanghai"
  "-Duser.language=tr -Duser.country=TR -Duser.timezone=Pacific/Kiritimati"
  "-Duser.language=ja -Duser.country=JP -Duser.timezone=Europe/Berlin"
)

pass=0
fail=0
for id in $(seq 161 220); do
  dir="$EMIT/$id"
  [ -d "$dir/classes" ] || { echo "$id SKIP no classes"; fail=$((fail+1)); continue; }
  ok=1
  for v in "${VARIANTS[@]}"; do
    # shellcheck disable=SC2086
    ( cd "$dir" && "$JAVA" -Dfile.encoding=UTF-8 -Dstdout.encoding=UTF-8 $v \
        -classpath classes Main ) > "$dir/actual_alt.txt" 2> "$dir/stderr_alt.txt"
    code=$?
    same=1
    python3 - "$dir/expected.txt" "$dir/actual_alt.txt" <<'PY' || same=0
import sys
a = open(sys.argv[1], 'rb').read().decode('utf-8').replace('\r\n', '\n').rstrip()
b = open(sys.argv[2], 'rb').read().decode('utf-8').replace('\r\n', '\n').rstrip()
sys.exit(0 if a == b else 1)
PY
    if [ "$code" -ne 0 ] || [ "$same" -ne 1 ]; then
      ok=0
      echo "$id FAILED under: $v (exit=$code)"
    fi
  done
  if [ "$ok" -eq 1 ]; then
    pass=$((pass+1))
  else
    fail=$((fail+1))
  fi
done

echo "variants=${#VARIANTS[@]} pass=$pass fail=$fail"
[ "$fail" -eq 0 ]
