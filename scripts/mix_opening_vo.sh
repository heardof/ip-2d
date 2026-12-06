#!/usr/bin/env bash
# 把固定人声 + 开场音效混进开场四版（无声底片 -> *_vo.mp4 / *_vo_sfx.mp4）
# 用法：bash scripts/mix_opening_vo.sh assets/audio/voice_open_youth.wav
set -euo pipefail
cd "$(dirname "$0")/.."

VOICE="${1:-assets/audio/voice_open_youth.wav}"
CLICK=assets/audio/sfx_click.wav
WHOOSH=assets/audio/sfx_whoosh.wav

for v in A B; do
  for r in 9x16 16x9; do
    silent="assets/opening/v3/${v}_open_3s_${r}.mp4"
    vo="assets/opening/v3/${v}_open_3s_${r}_vo.mp4"
    vosfx="assets/opening/v3/${v}_open_3s_${r}_vo_sfx.mp4"

    # 1) 人声：0.36s 起播
    ffmpeg -y -loglevel error -i "$silent" -i "$VOICE" \
      -filter_complex "[1:a]adelay=360|360,volume=0.92,apad[a]" \
      -map 0:v -map "[a]" -t 3.375 -c:v copy -c:a aac -b:a 160k "$vo"

    # 2) 再叠音效：花字咔 0.86s(0.5) + 光带呼鸣 2.52s(0.55)
    ffmpeg -y -loglevel error -i "$vo" -i "$CLICK" -i "$WHOOSH" \
      -filter_complex "[1:a]adelay=860|860,volume=0.5[c];[2:a]adelay=2520|2520,volume=0.55[w];[0:a][c][w]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.95,apad[a]" \
      -map 0:v -map "[a]" -t 3.375 -c:v copy -c:a aac -b:a 160k "$vosfx"
    echo "done: $vo / $vosfx"
  done
done
