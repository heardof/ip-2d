#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
用 Kokoro-82M（Apache-2.0，本地 CPU 可跑）合成固定男主人声。

安装：
    pip install "kokoro>=0.9.4" soundfile
    # 中文还需要 espeak-ng：apt install espeak-ng

用法：
    python3 scripts/tts_kokoro.py --text "大家好，我是吃饭不放盐。" --out assets/audio/line.wav
    python3 scripts/tts_kokoro.py --file script.txt --out assets/audio/ep01.wav --speed 0.95

规矩：全片只用一个 --voice，不要每期换；语速 0.92–0.98 之间微调即可。
"""
import argparse
import os
import sys

DEFAULT_VOICE = os.environ.get("IP_VOICE", "zm_010")  # 定版后写死这里，保证每期一致
DEFAULT_LANG = "z"  # Kokoro 中文 lang_code


def synth(text, out, voice=DEFAULT_VOICE, speed=0.95):
    try:
        import soundfile as sf
        from kokoro import KPipeline
    except ImportError:
        sys.exit("缺少依赖：pip install 'kokoro>=0.9.4' soundfile（中文还需 apt install espeak-ng）")

    pipe = KPipeline(lang_code=DEFAULT_LANG)
    chunks = []
    # KPipeline 会按标点自己切句，这里把每段拼起来
    for _, _, audio in pipe(text, voice=voice, speed=speed):
        chunks.append(audio)
    if not chunks:
        sys.exit("没有生成音频，检查文本或音色编号")
    import numpy as np
    audio = np.concatenate(chunks)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sf.write(out, audio, 24000)  # Kokoro 原生 24kHz
    print(f"written: {out}  voice={voice}  speed={speed}  samples={len(audio)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", default="")
    ap.add_argument("--file", default="")
    ap.add_argument("--voice", default=DEFAULT_VOICE)
    ap.add_argument("--speed", type=float, default=0.95)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.file:
        text = open(a.file, encoding="utf-8").read().strip()
    else:
        text = a.text.strip()
    if not text:
        sys.exit("--text 或 --file 至少要给一个")
    synth(text, a.out, a.voice, a.speed)


if __name__ == "__main__":
    main()
