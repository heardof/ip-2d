#!/usr/bin/env python3
"""全库响度体检 / 归一。

用法：
  python3 scripts/audio_qa.py            # 只体检，打印表格 + 异常标记
  python3 scripts/audio_qa.py --fix      # 把超出带的文件线性归一到 TARGET_LUFS / TP_LIMIT

规则（短视频平台通用口径）：
  - 综合响度 I 目标 -16 LUFS，允许 ±1 LU
  - 真峰值 TP ≤ -1.5 dBFS（避免平台二次压缩削波）
  - 只重编码音轨，视频流 -c:v copy，不改画面、不改时长
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET_LUFS = -16.0
TOL = 1.0
TP_LIMIT = -1.5

GLOBS = [
    "assets/opening/v3/*_vo_sfx.mp4",
    "assets/closing/*_vo.mp4",
    "assets/audio/vo_line_*.wav",
    "assets/audio/voice_open_youth.wav",
    "assets/audio/voice_main_youth.wav",
]


def targets():
    import glob
    out = []
    for g in GLOBS:
        out += sorted(glob.glob(os.path.join(ROOT, g)))
    return out


def measure(path):
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", path,
         "-af", "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\}", p.stderr, re.S)
    if not m:
        return None
    d = json.loads(m.group(0))
    return float(d["input_i"]), float(d["input_tp"])


def fix(path, cur_i, cur_tp):
    gain = TARGET_LUFS - cur_i
    # 线性增益后仍超峰值就压到 TP_LIMIT
    gain = min(gain, TP_LIMIT - cur_tp)
    gain_db = round(gain, 2)
    tmp = path + ".qatmp" + os.path.splitext(path)[1]
    if path.endswith(".wav"):
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", path,
               "-af", f"volume={gain_db}dB", "-ar", "48000", tmp]
    else:
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", path,
               "-af", f"volume={gain_db}dB",
               "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", tmp]
    subprocess.run(cmd, check=True)
    os.replace(tmp, path)
    return gain_db


def main():
    do_fix = "--fix" in sys.argv
    print(f"{'文件':<44}{'I LUFS':>9}{'TP dB':>9}  状态")
    bad = 0
    for f in targets():
        r = measure(f)
        if not r:
            print(f"{os.path.relpath(f, ROOT):<44}{'—':>9}{'—':>9}  无法解析")
            bad += 1
            continue
        i, tp = r
        flags = []
        if abs(i - TARGET_LUFS) > TOL:
            flags.append("响度偏" + ("高" if i > TARGET_LUFS else "低"))
        if tp > TP_LIMIT:
            flags.append("峰值超线")
        rel = os.path.relpath(f, ROOT)
        print(f"{rel:<44}{i:>9.2f}{tp:>9.2f}  {' / '.join(flags) or '✓'}")
        if flags:
            bad += 1
            if do_fix:
                g = fix(f, i, tp)
                i2, tp2 = measure(f)
                print(f"{'':<44}{i2:>9.2f}{tp2:>9.2f}  ↳ 已归一（{g:+.2f} dB）")
    print(f"\n{len(targets())} 个文件，异常 {bad} 个（目标 {TARGET_LUFS} LUFS ±{TOL}，TP ≤ {TP_LIMIT}）")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
