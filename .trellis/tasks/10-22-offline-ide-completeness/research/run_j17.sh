#!/usr/bin/env bash
# Compiles and runs every emitted Java topic with the real JDK 17 in
# qfli-java-build. Prints one TSV line per topic: id<TAB>status<TAB>detail
set -u

JDK=/usr/lib/jvm/java-17-openjdk-amd64
JAVAC="$JDK/bin/javac"
JAVA="$JDK/bin/java"
ROOT=${1:?usage: run_j17.sh <emit-dir>}
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

"$JAVAC" -version 2>&1 | sed 's/^/javac_version\t/'
"$JAVA" -version 2>&1 | head -1 | sed 's/^/java_version\t/'
printf 'jdk_home\t%s\n' "$JDK"

for dir in "$ROOT"/t*/; do
  id=$(basename "$dir")
  classes="$WORK/$id"
  mkdir -p "$classes"
  if ! "$JAVAC" -encoding UTF-8 -d "$classes" "$dir/Main.java" > "$WORK/$id.compile" 2>&1; then
    printf '%s\tCOMPILE_FAIL\t%s\n' "$id" "$(tr '\n' ' ' < "$WORK/$id.compile" | cut -c1-400)"
    continue
  fi
  major=$("$JDK/bin/javap" -verbose -cp "$classes" Main 2>/dev/null | awk -F': ' '/major version/ {print $2; exit}')
  ( cd "$WORK" && "$JAVA" -Dfile.encoding=UTF-8 -Dstdout.encoding=UTF-8 -Dstderr.encoding=UTF-8 -cp "$classes" Main \
      > "$WORK/$id.out" 2> "$WORK/$id.err" )
  code=$?
  expected=$(sed -e 's/\r$//' "$dir/expected.txt")
  actual=$(sed -e 's/\r$//' "$WORK/$id.out")
  if [ "$code" -ne 0 ]; then
    printf '%s\tRUN_EXIT_%s\t%s\n' "$id" "$code" "$(tr '\n' ' ' < "$WORK/$id.err" | cut -c1-400)"
  elif [ "$expected" = "$actual" ]; then
    printf '%s\tOK\tclassmajor=%s\n' "$id" "$major"
  else
    printf '%s\tOUTPUT_MISMATCH\t%s\n' "$id" "$(printf '%s' "$actual" | tr '\n' '|' | cut -c1-400)"
  fi
done
