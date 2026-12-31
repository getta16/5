#!/bin/bash
# re-renders every video frame at the recorded narration's exact length (keyframes are reused); resumable
PY=${PY:-python3}; export KPD_FR=${KPD_FR:-v2/}; cd "$(dirname "$0")"
for j in "s4a.py" "s1.py" "s1.py end" "s2.py 2a0" "s2.py trowel" "s2.py 2a1" "s2.py 2b" "s2.py 2c0" "s2.py 2c1" "s3.py a" "s3.py b" "s4.py b" "s5.py a" "s5.py b" "s6.py" "s7.py"; do
  $PY -W ignore scenes/$j frames 2>&1 | grep --line-buffered -vE "^(Fra|[0-9]+:[0-9])"
done
echo RETIME DONE
