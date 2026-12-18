#!/bin/sh
# Golden-output tests: runs every case in tests/cases.txt and compares the
# output (stdout + stderr + exit code) with tests/expected/<name>.txt.
# Usage: sh tests/run_golden.sh            -> compare
#        sh tests/run_golden.sh --update   -> rewrite expected files (check them by hand first!)
BIN=./bin/smartsched
DIR=tests
pass=0; fail=0
TMP=$(mktemp)

grep -v '^#' "$DIR/cases.txt" | grep -v '^[[:space:]]*$' | while IFS='|' read -r name args input; do
    name=$(echo "$name" | xargs); args=$(echo "$args" | xargs); input=$(echo "$input" | xargs)
    # shellcheck disable=SC2086
    $BIN $args "$DIR/cases/$input" > "$TMP" 2>&1
    echo "exit code: $?" >> "$TMP"
    if [ "$1" = "--update" ]; then
        cp "$TMP" "$DIR/expected/$name.txt"
        echo "updated  $name"
    elif diff -u "$DIR/expected/$name.txt" "$TMP" > /dev/null 2>&1; then
        echo "PASS  $name"
    else
        echo "FAIL  $name"
        diff -u "$DIR/expected/$name.txt" "$TMP" | head -20
        echo "x" >> "$TMP.failed"
    fi
done

rm -f "$TMP"
if [ -f "$TMP.failed" ]; then
    rm -f "$TMP.failed"
    echo "Golden tests: some cases FAILED"
    exit 1
fi
[ "$1" = "--update" ] || echo "Golden tests: all cases passed"
