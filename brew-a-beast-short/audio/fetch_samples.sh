#!/usr/bin/env bash
# Instrument samples for score.py (not committed). Piano: Salamander Grand Piano (A. Holm). Strings/harp: tonejs-instruments (CC-BY 3.0).
set -euo pipefail; cd "$(dirname "$0")"; mkdir -p samples; T=$(mktemp -d)
for p in @audio-samples/piano-mp3-velocity8:pno8 @audio-samples/piano-mp3-velocity5:pno5 tonejs-instrument-cello-mp3:cello tonejs-instrument-violin-mp3:violin tonejs-instrument-contrabass-mp3:bass tonejs-instrument-harp-mp3:harp; do
  n=${p#*:}; k=${p%:*}; mkdir -p "$T/$n" "samples/$n"; (cd "$T/$n" && npm pack --silent "$k" >/dev/null && tar xzf ./*.tgz); find "$T/$n/package" -name '*.mp3' -exec cp {} "samples/$n/" \;
done; rm -rf "$T"
