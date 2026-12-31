#!/bin/bash
# redo only the cheap frame pass of the named shots, e.g. render_fix.sh "s2.py 2c1" "s3.py a"
PY=${PY:-python3}; cd "$(dirname "$0")"
for j in "$@"; do $PY -W ignore scenes/$j frames 2>&1 | grep --line-buffered -vE "^(Fra|[0-9]+:[0-9])"; done
echo FIX DONE
