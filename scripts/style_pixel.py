#!/usr/bin/env python3
"""像素风 v2：整数缩放 + 有限调色板（纯程序化）
用法：python3 scripts/style_pixel.py [--still 6,26,50]
要点：先降到 43x125 低分辨率 sprite 再整数 ×12 最近邻放大，保证每个像素块严格 12px 硬边。
"""
import os, math, argparse, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets/styles/raw/pixel.png")
OUT_DIR = os.path.join(ROOT, "assets/styles/clips")
W, H, FPS, FRAMES = 1080, 1920, 24, 52
BG = (14, 17, 22)
K = 9                       # 放大倍数（整数）
SPR_H = 170                 # 低分辨率高度
TOP = 250                   # 头顶位置（final 像素，12 的倍数）
CH = SPR_H * K


def sprite():
    im = Image.open(SRC).convert("RGBA")
    im = im.crop(im.split()[-1].getbbox())
    flat = Image.new("RGB", im.size, BG)
    flat.paste(im, (0, 0), im)
    wl = round(SPR_H * im.width / im.height)
    low = flat.resize((wl, SPR_H), Image.BOX)
    low = ImageEnhance.Color(low).enhance(2.2)   # 小图易灰，先提饱和再限量
    low = low.quantize(colors=15, method=Image.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    # 保住透明：低分辨率 alpha 二值化，避免把背景色当成角色像素（否则出黑方块）
    am = im.split()[-1].resize((wl, SPR_H), Image.BOX).point(lambda v: 255 if v > 120 else 0)
    low.putalpha(am)
    return low, wl


def background():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(9)
    # 4px 像素点阵，很淡的星尘
    for _ in range(2600):
        x = int(rng.integers(0, W // 4)) * 4
        y = int(rng.integers(0, H // 4)) * 4
        v = int(rng.integers(18, 30))
        d.rectangle([x, y, x + 3, y + 3], fill=(v, v + 3, v + 7))
    return img


def build_frame(i, n, low, wl, bg):
    t = i / max(n - 1, 1)
    step = (int(t * 4) % 2)            # 2 帧一换，像素级起伏
    bob = step * K                     # 12px 整数位移
    up = low.resize((wl * K, CH), Image.NEAREST)
    x = int((W - wl * K) / 2 // K * K)
    y = 1736 - CH + bob
    upmask = up.split()[-1]

    canvas = bg.copy()
    # 地影像素椭圆
    sh = Image.new("RGB", (wl * K, 30), BG)
    dd = ImageDraw.Draw(sh)
    dd.ellipse([4, 4, wl * K - 5, 28], fill=(9, 11, 15))
    canvas.paste(sh, (x, 1740))
    canvas.paste(up.convert("RGB"), (x, y), upmask)
    return canvas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", type=str, default="")
    args = ap.parse_args()
    low, wl = sprite()
    bg = background()
    os.makedirs(OUT_DIR, exist_ok=True)
    if args.still:
        for s in [int(x) for x in args.still.split(",")]:
            build_frame(s, FRAMES, low, wl, bg).save(f"/tmp/px_{s:02d}.png")
        print("stills ok", wl, "x", SPR_H)
        return
    tmp = os.path.join(OUT_DIR, "pixel_tmp.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
           "-crf", "29", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(FRAMES):
        p.stdin.write(np.asarray(build_frame(i, FRAMES, low, wl, bg), dtype=np.uint8).tobytes())
    p.stdin.close(); p.wait()
    os.replace(tmp, os.path.join(OUT_DIR, "pixel.mp4"))
    build_frame(26, FRAMES, low, wl, bg).save(os.path.join(OUT_DIR, "pixel_still.jpg"), quality=88)
    print("pixel.mp4 done")


if __name__ == "__main__":
    main()
