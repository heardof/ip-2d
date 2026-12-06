#!/usr/bin/env bash
# 把开场音效（花字咔 + 光带呼鸣）混进配音版四版
# 用法：bash scripts/mix_opening_sfx.sh
set -euo pipefail
cd "$(dirname "$0")/.."

CLICK=assets/audio/sfx_click.wav
WHOOSH=assets/audio/sfx_whoosh.wav

for v in A B; do
  for r in 9x16 16x9; do
    src="assets/opening/v3/${v}_open_3s_${r}_vo.mp4"
    out="assets/opening/v3/${v}_open_3s_${r}_vo_sfx.mp4"
    ffmpeg -y -loglevel error -i "$src" -i "$CLICK" -i "$WHOOSH" \
      -filter_complex "[1:a]adelay=860|860,volume=0.5[c];[2:a]adelay=2520|2520,volume=0.55[w];[0:a][c][w]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.95[a]" \
      -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 160k "$out"
    echo "done: $out"
  done
done
