#!/usr/bin/env bash
# 一条命令重建 / 自检整库
#   bash build.sh check            规格自检（开场/片尾/风格/转场/角标/音轨，秒级）
#   bash build.sh captions         重出开场/片尾 SRT 字幕（供平台挂字幕）
#   bash build.sh audio            响度体检（-16 LUFS ±1 / TP ≤ -1.5，--fix 归一）
#   bash build.sh sync             核对本地与 GitHub 远端文件是否一一对应
#   bash build.sh opening          重出开场四版 + 配音 + 音效
#   bash build.sh styles           重出程序化风格样片（剪纸/水彩/沙画/VHS/蜡笔）
#   bash build.sh all              全量重出后再自检
set -uo pipefail
cd "$(dirname "$0")"

VOICE=assets/audio/voice_open_youth.wav
FAIL=0

need() { command -v "$1" >/dev/null 2>&1 || { echo "缺少依赖：$1"; exit 1; }; }

# 输出：宽x高|帧数|时长
probe() {
  ffprobe -v error -count_frames -select_streams v:0 \
    -show_entries stream=width,height,nb_read_frames -show_entries format=duration \
    -of "csv=p=0:s=x" "$1" | tr '\n' '|' | tr 'x' '|'
}

check() {
  echo "== 规格自检 =="
  for f in assets/opening/v3/*.mp4; do
    IFS='|' read -r w h n dur _ < <(probe "$f")
    sz=$(stat -c%s "$f")
    if [[ "$f" == *"_c1.mp4" ]]; then          # 旧低沉声留档：只查体积
      (( sz > 1048576 )) && { echo "  ✗ $f  ${sz}B"; FAIL=1; }
      continue
    fi
    if [[ "$w" != "1080" && "$w" != "1920" ]] || (( sz > 1048576 )) || (( n != 72 )); then
      echo "  ✗ $f  ${w}x${h} frames=$n ${sz}B"; FAIL=1
    fi
    awk -v d="$dur" 'BEGIN{exit !(d>2.9 && d<3.1)}' || { echo "  ✗ $f  时长 ${dur}s（应 3.0s）"; FAIL=1; }
  done

  for f in assets/closing/closing*.mp4; do
    IFS='|' read -r w h n dur _ < <(probe "$f")
    sz=$(stat -c%s "$f")
    if [[ "$w" != "1080" && "$w" != "1920" ]] || (( sz > 1048576 )) || (( n != 84 )); then
      echo "  ✗ $f  ${w}x${h} frames=$n ${sz}B"; FAIL=1
    fi
    awk -v d="$dur" 'BEGIN{exit !(d>3.4 && d<3.6)}' || { echo "  ✗ $f  时长 ${dur}s（应 3.5s）"; FAIL=1; }
  done

  for f in assets/styles/clips/*.mp4; do
    IFS='|' read -r w h n dur _ < <(probe "$f")
    sz=$(stat -c%s "$f")
    if [[ "$w" != "1080" || "$h" != "1920" ]] || (( sz > 1048576 )) || (( n != 52 )); then
      echo "  ✗ $f  ${w}x${h} frames=$n ${sz}B"; FAIL=1
    fi
  done

  for f in assets/transition/*.mp4; do
    IFS='|' read -r w h n dur _ < <(probe "$f")
    sz=$(stat -c%s "$f")
    [[ "$w" != "1080" || "$h" != "1920" ]] && { echo "  ✗ $f  ${w}x${h}"; FAIL=1; }
    (( n < 16 || n > 20 )) && { echo "  ✗ $f  frames=$n（应 16–19）"; FAIL=1; }
    (( sz > 1048576 )) && { echo "  ✗ $f  ${sz}B"; FAIL=1; }
  done

  declare -A brand=([avatar_mark.png]="360 360" [badge_horizontal.png]="760 140" [badge_vertical.png]="150 760")
  for name in "${!brand[@]}"; do
    f=assets/branding/$name
    [[ -f "$f" ]] || { echo "  ✗ 缺少 $f"; FAIL=1; continue; }
    actual=$(python3 -c "from PIL import Image;print('%d %d'%Image.open('$f').size)" 2>/dev/null)
    [[ "$actual" != "${brand[$name]}" ]] && { echo "  ✗ $f  ${actual}（应 ${brand[$name]}）"; FAIL=1; }
  done

  for f in assets/audio/voice_open_youth.wav assets/audio/vo_line_open.wav \
           assets/audio/vo_line_close.wav assets/audio/sfx_click.wav assets/audio/sfx_whoosh.wav; do
    [[ -s "$f" ]] || { echo "  ✗ 缺少音轨 $f"; FAIL=1; }
  done

  total=$(du -sh . | cut -f1)
  if (( FAIL == 0 )); then echo "  ✓ 全部通过（仓库 $total）"; else echo "  ✗ 存在不合规文件"; fi
  return $FAIL
}

sync() {
  local TOKEN="${GH_IP2D_TOKEN:-}"
  [[ -z "$TOKEN" && -f /home/user/.gh_ip2d_token ]] && TOKEN=$(cat /home/user/.gh_ip2d_token)
  [[ -z "$TOKEN" ]] && { echo "没有找到推送凭证"; return 1; }
  echo "== 远端一致性 =="
  GH_TOKEN="$TOKEN" python3 - <<'PY'
import json, os, subprocess, urllib.request
tok = os.environ["GH_TOKEN"]
req = urllib.request.Request(
    "https://api.github.com/repos/heardof/ip-2d/git/trees/main?recursive=1",
    headers={"Authorization": "token " + tok})
d = json.load(urllib.request.urlopen(req))
remote = {t["path"] for t in d["tree"] if t["type"] == "blob"}
local = set(subprocess.check_output(["git", "ls-files"], text=True).split("\n")) - {""}
missing, extra = sorted(local - remote), sorted(remote - local)
print("  本地 %d / 远端 %d" % (len(local), len(remote)))
for p in missing: print("  ✗ 未推送:", p)
for p in extra: print("  ✗ 远端多余:", p)
ok = not missing and not extra
print("  ✓ 完全一致" if ok else "  ✗ 存在差异")
raise SystemExit(0 if ok else 1)
PY
}

case "${1:-check}" in
  check) need ffprobe; check ;;
  sync) need python3; sync ;;
  captions) need python3; python3 scripts/make_srt.py ;;
  audio) need python3; python3 scripts/audio_qa.py "${@:2}" ;;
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
  *) echo "用法：bash build.sh [check|sync|captions|audio|opening|styles|all]"; exit 1 ;;
esac
