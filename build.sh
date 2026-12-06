#!/usr/bin/env bash
# 一条命令重建 / 自检整库
#   bash build.sh check            只跑规格自检（最快，秒级）
#   bash build.sh opening          重出开场四版 + 配音 + 音效
#   bash build.sh styles           重出三条程序化风格样片（剪纸/水彩/沙画/VHS/蜡笔）
#   bash build.sh all              全量重出后再自检
set -uo pipefail
cd "$(dirname "$0")"

VOICE=assets/audio/voice_open_youth.wav
FAIL=0

need() { command -v "$1" >/dev/null 2>&1 || { echo "缺少依赖：$1"; exit 1; }; }

check() {
  echo "== 规格自检 =="
  for f in assets/opening/v3/*.mp4; do
    dim=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0:s=x "$f")
    w=${dim%x*}; h=${dim#*x}
    sz=$(stat -c%s "$f")
    if [[ "$w" != "1080" && "$w" != "1920" ]] || (( sz > 1048576 )); then
      echo "  ✗ $f  ${w}x${h} ${sz}B"; FAIL=1
    fi
  done
  for f in assets/styles/clips/*.mp4; do
    dim=$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0:s=x "$f")
    w=${dim%x*}; h=${dim#*x}
    sz=$(stat -c%s "$f")
    n=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$f")
    if [[ "$w" != "1080" || "$h" != "1920" ]] || (( sz > 1048576 )) || (( n != 52 )); then
      echo "  ✗ $f  ${w}x${h} frames=$n ${sz}B"; FAIL=1
    fi
  done
  for f in assets/transition/*.mp4; do
    sz=$(stat -c%s "$f"); (( sz > 1048576 )) && { echo "  ✗ $f  ${sz}B"; FAIL=1; }
  done
  total=$(du -sh . | cut -f1)
  (( FAIL == 0 )) && echo "  ✓ 全部通过（仓库 $total）" || echo "  ✗ 存在不合规文件"
  return $FAIL
}

case "${1:-check}" in
  check) need ffprobe; check ;;
  opening) need python3; need ffmpeg
    python3 scripts/make_opening.py || exit 1
    bash scripts/mix_opening_vo.sh "$VOICE" || exit 1
    check ;;
  styles) need python3; need ffmpeg
    python3 scripts/style_papercut.py || exit 1
    python3 scripts/style_watercolor.py || exit 1
    [[ -f scripts/style_render_extra.py ]] && python3 scripts/style_render_extra.py sand vhs crayon
    check ;;
  all) bash "$0" opening && bash "$0" styles ;;
  *) echo "用法：bash build.sh [check|opening|styles|all]"; exit 1 ;;
esac
