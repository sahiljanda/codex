#!/usr/bin/env bash
# Rebuild everything: voice timing -> score + SFX + mix -> 3D render -> final MP4s. Needs node + playwright, python (numpy scipy soundfile), ffmpeg.
set -euo pipefail; cd "$(dirname "$0")"; mkdir -p out
[ -d audio/samples ] || audio/fetch_samples.sh
python3 audio/build_vo.py; python3 audio/score.py
[ "${1:-}" = "--audio-only" ] || node render.mjs out/video.mp4 --crf 18
ffmpeg -hide_banner -loglevel error -y -i out/video.mp4 -i audio/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -movflags +faststart out/brew-a-beast-short_1080x1920.mp4
ffmpeg -hide_banner -loglevel error -y -i out/brew-a-beast-short_1080x1920.mp4 -vf scale=540:960:flags=lanczos -c:v libx264 -preset slow -crf 25 -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart out/brew-a-beast-short_preview_540x960.mp4
