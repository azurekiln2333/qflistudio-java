#!/usr/bin/env bash
# Real-JDK17 compile+run sweep for Java content batch B (topics 161..220).
#
# Usage (inside WSL distro qfli-java-build):
#   bash run_j17_io_time.sh /mnt/d/.../research/io-time-emit [tsv-output]
#
# The emit directory is produced by verify_io_time_topics.dart --emit: it holds
# one <id>/Main.java plus one <id>/expected.txt per topic. This script compiles
# each program with `javac --release 17 -encoding UTF-8` and runs it on the real
# JDK 17, then diffs stdout against expected.txt byte for byte.
set -u

JDK=/usr/lib/jvm/java-17-openjdk-amd64
JAVAC="$JDK/bin/javac"
JAVA="$JDK/bin/java"
EMIT=${1:?emit dir required}
OUT=${2:-$EMIT/results.tsv}

echo -e "id\tstatus\texit\tjavac\tjava" > "$OUT"
JAVAC_V=$("$JAVAC" -version 2>&1)
JAVA_V=$("$JAVA" -version 2>&1 | head -1)

pass=0
fail=0
for id in $(seq 161 220); do
  dir="$EMIT/$id"
  [ -d "$dir" ] || { echo -e "$id\tMISSING\t-\t-\t-" >> "$OUT"; fail=$((fail+1)); continue; }
  rm -rf "$dir/classes"
  mkdir -p "$dir/classes"
  if ! ( cd "$dir" && "$JAVAC" --release 17 -encoding UTF-8 -d classes Main.java ) > "$dir/javac.log" 2>&1; then
    echo -e "$id\tCOMPILE_ERROR\t-\t$JAVAC_V\t$JAVA_V" >> "$OUT"
    fail=$((fail+1))
    continue
  fi
  ( cd "$dir" && "$JAVA" -Dfile.encoding=UTF-8 -Dstdout.encoding=UTF-8 -classpath classes Main ) \
    > "$dir/actual.txt" 2> "$dir/stderr.txt"
  code=$?
  # Normalise a single trailing newline only, exactly like the product verifier.
  python3 - "$dir/expected.txt" "$dir/actual.txt" <<'PY'
import sys
a = open(sys.argv[1], 'rb').read().decode('utf-8').replace('\r\n', '\n').rstrip()
b = open(sys.argv[2], 'rb').read().decode('utf-8').replace('\r\n', '\n').rstrip()
sys.exit(0 if a == b else 1)
PY
  same=$?
  if [ "$code" -eq 0 ] && [ "$same" -eq 0 ]; then
    echo -e "$id\tOK\t$code\t$JAVAC_V\t$JAVA_V" >> "$OUT"
    pass=$((pass+1))
  else
    echo -e "$id\tMISMATCH\texit=$code\tdiff=$same\t$JAVA_V" >> "$OUT"
    fail=$((fail+1))
  fi
done

echo "toolchain: $JAVAC_V / $JAVA_V"
echo "pass=$pass fail=$fail"
[ "$fail" -eq 0 ]
