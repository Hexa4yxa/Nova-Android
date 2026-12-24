#!/usr/bin/env bash
# Usage: from the repository root, pass a temporary directory. stdout is the candidate path.
set -euo pipefail
root="$PWD"
base="$root/GENESIS/baseline/NOVA60.py"
printf '%s  %s\n' '1ecfbfd64b83006a0ee285573d239b6378242b9589f7a05d8cdecdafceadcbef' "$base" | sha256sum -c - >&2
if [ -f "$root/GENESIS/NOVA61.py" ]; then
  echo 'Mode: integrated v0.61 candidate (not release certification).' >&2
  printf '%s\n' "$root/GENESIS/NOVA61.py"
else
  stage="$1"
  cp "$base" "$stage/NOVA60.py"
  for p in 061-family-housing.patch 061-time-gemma.patch 061-idle-handoff.patch; do
    (cd "$stage" && git apply --check "$root/GENESIS/patches/$p" && git apply "$root/GENESIS/patches/$p")
  done
  echo 'Mode: staging only; preliminary strategy is not included.' >&2
  printf '%s\n' "$stage/NOVA60.py"
fi
