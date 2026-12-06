#!/usr/bin/env bash
# 片尾配音混音：bash scripts/mix_closing.sh [voice.wav]
set -euo pipefail
cd "$(dirname "$0")/.."
V="${1:-assets/audio/vo_line_close.wav}"
for r in 9x16 16x9; do
  for v in "" _B; do
  ffmpeg -y -v error -i "assets/closing/closing${v}_$r.mp4" -i "$V" \
    -filter_complex "[1:a]adelay=300|300,volume=1.0[a]" \
    -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 128k -t 3.5 \
    "assets/closing/closing${v}_${r}_vo.mp4"
  echo "done: assets/closing/closing${v}_${r}_vo.mp4 $(du -h assets/closing/closing${v}_${r}_vo.mp4 | cut -f1)"
  done
done
