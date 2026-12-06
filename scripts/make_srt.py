#!/usr/bin/env python3
"""生成开场/片尾的字幕文件（SRT + 纯文本），供抖音/视频号上传时挂字幕。

时间轴与混音脚本一致：
  开场 voice_open_youth.wav 2.076s，从 0.32s 起；
  片尾 vo_line_close.wav 3.033s，从 0.30s 起，按逗号断成两条。

用法：python3 scripts/make_srt.py
输出：assets/captions/opening.srt、closing.srt、opening.txt、closing.txt
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "captions")
os.makedirs(OUT, exist_ok=True)


def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")


def build(cues):
    lines = []
    for i, (a, b, text) in enumerate(cues, 1):
        lines.append(f"{i}\n{ts(a)} --> {ts(b)}\n{text}\n")
    return "\n".join(lines)


OPEN_START = 0.32
OPEN_LEN = 2.076
opening = [(OPEN_START, OPEN_START + OPEN_LEN, "大家好，我是吃饭不放盐。")]

CLOSE_START = 0.30
CLOSE_LEN = 3.033
split = CLOSE_START + CLOSE_LEN * 0.40
closing = [
    (CLOSE_START, split, "少盐，多味。"),
    (split + 0.08, CLOSE_START + CLOSE_LEN, "我是吃饭不放盐，下期见。"),
]

for name, cues in (("opening", opening), ("closing", closing)):
    with open(os.path.join(OUT, f"{name}.srt"), "w", encoding="utf-8") as f:
        f.write(build(cues))
    with open(os.path.join(OUT, f"{name}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(c[2] for c in cues) + "\n")

print("已写出：")
for p in sorted(os.listdir(OUT)):
    print("  assets/captions/" + p)
