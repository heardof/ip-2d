#!/usr/bin/env python3
"""水彩风 v2：湿边晕染 + 纸纹颗粒 + 冷白纸底（纯程序化，不上生图）
用法：python3 scripts/style_watercolor.py [--still 8,26,50]
要点：湿边靠「模糊 alpha 减去 alpha」得到的水痕带，乘深一档颜色；不做整体过曝。
"""
import os, math, argparse, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets/ip_a/base.png")
OUT_DIR = os.path.join(ROOT, "assets/styles/clips")
W, H, FPS, FRAMES = 1080, 1920, 24, 52
PAPER = (238, 234, 226)


def ease_out(t):
    return 1 - (1 - t) ** 3


def person_layer(target_h=1520):
    im = Image.open(SRC).convert("RGBA")
    im = im.crop(im.split()[-1].getbbox())
    a = im.split()[-1].point(lambda v: 255 if v > 200 else 0)
    im.putalpha(a)
    # 水彩化：保细节的柔化 + 提饱和 + 收高光，避免糊成厚涂
    col = ImageEnhance.Color(im.convert("RGB")).enhance(1.35)
    soft = col.filter(ImageFilter.GaussianBlur(1.6))
    col = Image.blend(col, soft, 0.42)
    col = ImageEnhance.Contrast(col).enhance(1.08)
    arr = np.asarray(col).astype(np.float32)
    arr = np.clip(arr, 0, 244) / 244.0
    arr = np.clip(arr * 1.02, 0, 1) ** 0.96      # 轻压高光，别发白
    col = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGB")
    s = target_h / col.height
    body = col.resize((int(col.width * s), target_h), Image.LANCZOS)
    alpha = a.resize(body.size, Image.LANCZOS)

    # 湿边：模糊 alpha - alpha，得到轮廓内侧/外侧的一圈水痕
    blur_a = alpha.filter(ImageFilter.GaussianBlur(9))
    edge = ImageChops.subtract(blur_a, alpha)            # 外侧晕开的浅水
    inner = ImageChops.subtract(alpha, alpha.filter(ImageFilter.MinFilter(11)))
    wet = ImageChops.lighter(edge.point(lambda v: int(v * 0.9)), inner.point(lambda v: int(v * 1.6)))
    soft_a = alpha.filter(ImageFilter.GaussianBlur(1.4))  # 边不锐利，但不要破洞
    return body, soft_a, wet


def paper_base():
    rng = np.random.default_rng(21)
    g = np.clip(rng.normal(0, 1, (H, W)) * 15 + 240, 0, 255).astype(np.uint8)
    tex = Image.fromarray(g, "L").filter(ImageFilter.GaussianBlur(0.5))
    tc = np.asarray(tex).astype(np.float32) / 255.0
    arr = np.zeros((H, W, 3), np.float32)
    for c, v in enumerate(PAPER):
        arr[:, :, c] = v * (0.90 + 0.10 * tc)
    yy = np.linspace(0, 1, H).reshape(-1, 1, 1)
    arr = arr * (1.02 - 0.06 * yy)
    base = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    # 背景三块淡蓝灰水洗
    washes = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for (cx, cy, rx, ry, col, al) in [
        (230, 300, 470, 400, (176, 200, 222), 96),
        (880, 1450, 430, 540, (185, 205, 224), 88),
        (540, 980, 940, 740, (205, 214, 222), 46),
    ]:
        lay = Image.new("L", (W, H), 0)
        ImageDraw.Draw(lay).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255)
        lay = lay.filter(ImageFilter.GaussianBlur(min(rx, ry) * 0.45))
        w = Image.new("RGBA", (W, H), col + (0,))
        w.putalpha(lay.point(lambda v: int(v * al / 255)))
        washes = Image.alpha_composite(washes, w)
    base = Image.alpha_composite(base.convert("RGBA"), washes).convert("RGB")
    return base


def build_frame(i, n, body, alpha, wet, base):
    t = i / max(n - 1, 1)
    k = ease_out(min(1, t * 1.6))
    bob = 6 * math.sin(t * math.tau * 1.4)
    sc = 0.97 + 0.03 * k
    pw, ph = int(body.width * sc), int(body.height * sc)
    b = body.resize((pw, ph), Image.LANCZOS)
    a = alpha.resize((pw, ph), Image.LANCZOS)
    wt = wet.resize((pw, ph), Image.LANCZOS)
    px = int(540 - pw / 2)
    py = int(1780 - ph + bob)

    canvas = base.copy().convert("RGBA")

    # 外圈湿晕：淡蓝灰，向外扩一圈
    halo = Image.new("RGBA", (W, H), (150, 172, 194, 0))
    hm = Image.new("L", (W, H), 0)
    hm.paste(a.filter(ImageFilter.GaussianBlur(11)).point(lambda v: int(v * 0.30)), (px, py))
    halo.putalpha(hm)
    canvas = Image.alpha_composite(canvas, halo)

    # 人物本体
    pl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    a_soft = a.filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: int(v * 0.96))
    pl.paste(b, (px, py), a_soft)
    canvas = Image.alpha_composite(canvas, pl)

    # 湿边加深：水痕带乘一层偏冷的深色，透明度随呼吸轻变
    deep = Image.new("RGBA", (W, H), (86, 104, 126, 0))
    dm = Image.new("L", (W, H), 0)
    dm.paste(wt.point(lambda v: int(v * (0.55 + 0.08 * math.sin(t * math.tau)))), (px, py))
    deep.putalpha(dm)
    canvas = Image.alpha_composite(canvas, deep)

    # 纸纹颗粒只压中间调
    arr = np.asarray(canvas.convert("RGB")).astype(np.float32)
    lum = arr.mean(axis=2, keepdims=True) / 255.0
    grain = np.random.default_rng(33).normal(0, 1, (H, W, 1)).astype(np.float32)
    arr = arr + grain * 9 * (0.35 + 0.5 * (1 - np.abs(lum - 0.55)))
    arr = np.clip(arr, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", type=str, default="")
    args = ap.parse_args()
    body, alpha, wet = person_layer()
    base = paper_base()
    os.makedirs(OUT_DIR, exist_ok=True)
    if args.still:
        for s in [int(x) for x in args.still.split(",")]:
            build_frame(s, FRAMES, body, alpha, wet, base).save(f"/tmp/wc_{s:02d}.png")
        print("stills ok")
        return
    tmp = os.path.join(OUT_DIR, "watercolor_tmp.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
           "-crf", "29", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(FRAMES):
        p.stdin.write(np.asarray(build_frame(i, FRAMES, body, alpha, wet, base), dtype=np.uint8).tobytes())
    p.stdin.close(); p.wait()
    os.replace(tmp, os.path.join(OUT_DIR, "watercolor.mp4"))
    build_frame(30, FRAMES, body, alpha, wet, base).save(os.path.join(OUT_DIR, "watercolor_still.jpg"), quality=88)
    print("watercolor.mp4 done")


if __name__ == "__main__":
    main()
