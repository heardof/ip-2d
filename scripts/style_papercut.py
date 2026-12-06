#!/usr/bin/env python3
"""剪纸风样片 v2：分层纸感 + 硬投影 + 纸纤维（纯程序化，不上生图）
用法：python3 scripts/style_papercut.py                 # 1080x1920 / 52 帧 / 2.167s
      python3 scripts/style_papercut.py --still 8,26,50  # 抽帧到 /tmp
取 assets/ip_a/base.png 做色阶分层；剪影阈值 200 去掉半透明毛边与烘焙投影。
"""
import os, math, argparse, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets/ip_a/base.png")
OUT_DIR = os.path.join(ROOT, "assets/styles/clips")
W, H, FPS, FRAMES = 1080, 1920, 24, 52
BG = (14, 17, 22)
CARD = (243, 237, 223)
EDGE = (214, 204, 182)


def ease_out(t):
    return 1 - (1 - t) ** 3


def person_layer(target_h=1400, colors=12):
    im = Image.open(SRC).convert("RGBA")
    bbox = im.split()[-1].getbbox()
    im = im.crop(bbox)
    a = im.split()[-1].point(lambda v: 255 if v > 200 else 0)
    im.putalpha(a)
    flat = ImageEnhance.Color(im.convert("RGB")).enhance(2.8)
    flat = flat.quantize(colors=colors, method=Image.MEDIANCUT).convert("RGB")
    flat.putalpha(a)
    s = target_h / flat.height
    body = flat.resize((int(flat.width * s), target_h), Image.LANCZOS)
    grow = body.split()[-1].filter(ImageFilter.MaxFilter(7))
    rim = Image.new("RGBA", body.size, (250, 246, 236, 255))
    rim.putalpha(grow)
    # 纸片厚度：再垫一层更深的米色剪影，错开几像素
    thick = Image.new("RGBA", body.size, (222, 212, 192, 255))
    thick.putalpha(grow)
    return body, rim, thick


def paper_texture():
    rng = np.random.default_rng(11)
    fine = rng.normal(0, 1, (H, W)).astype(np.float32)
    grain = Image.fromarray(np.clip(fine * 22 + 233, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.4))
    fib = rng.normal(0, 1, (H // 12 + 1, W)).astype(np.float32)
    fib = np.repeat(fib, 12, axis=0)[:H]
    fibers = Image.fromarray(np.clip(fib * 9 + 245, 0, 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(1.4))
    return Image.blend(grain, fibers, 0.5)


def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W * 0.70)) ** 2 + ((yy - H / 2) / (H * 0.70)) ** 2)
    v = np.clip(1 - 0.5 * np.clip(d - 0.6, 0, 2) ** 1.2, 0.42, 1)
    return Image.fromarray((v * 255).astype(np.uint8), "L")


def hard_shadow(mask, dx, dy, alpha):
    sh = Image.new("L", (W, H), 0)
    sh.paste(mask, (int(dx), int(dy)))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.putalpha(sh.point(lambda v: int(v * alpha)))
    return out


def build_frame(i, n, body, rim, thick, tex, vig):
    t = i / max(n - 1, 1)
    bg = Image.new("RGBA", (W, H), BG + (255,))
    bg = Image.composite(bg, Image.new("RGBA", (W, H), (0, 0, 0, 255)), vig)

    ang = -1.2 + 0.6 * ease_out(t)
    dx = 5 * math.sin(t * math.pi)
    cw, ch = 840, 1620
    card = Image.new("RGBA", (cw, ch), CARD + (255,))
    d = ImageDraw.Draw(card)
    d.rectangle([3, 3, cw - 4, ch - 4], outline=EDGE + (255,), width=2)
    card = card.rotate(ang, expand=True, resample=Image.BICUBIC)
    card_xy = (int(540 - card.width / 2 + dx), 1790 - card.height)

    card_mask = Image.new("L", (W, H), 0)
    card_mask.paste(card.split()[-1].point(lambda v: 255 if v > 8 else 0), card_xy)
    bg = Image.alpha_composite(bg, hard_shadow(card_mask, 18, 14, 0.42))
    cl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cl.paste(card, card_xy, card)
    bg = Image.alpha_composite(bg, cl)

    k = ease_out(min(1, t * 1.9))
    bob = 4 * math.sin(t * math.tau * 1.5)
    sc = 0.96 + 0.04 * k
    pw, ph = int(body.width * sc), int(body.height * sc)
    b2 = body.resize((pw, ph), Image.LANCZOS)
    r2 = rim.resize((pw, ph), Image.LANCZOS)
    px = int(540 - pw / 2 + dx)
    py = int(1750 - ph + bob)

    pmask = Image.new("L", (W, H), 0)
    pmask.paste(b2.split()[-1].point(lambda v: 255 if v > 170 else 0), (px, py))
    bg = Image.alpha_composite(bg, hard_shadow(pmask, 24, 15, 0.58))
    bg = Image.alpha_composite(bg, hard_shadow(pmask, 6, 4, 0.20))

    t2 = thick.resize((pw, ph), Image.LANCZOS)
    pl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pl.paste(t2, (px + 7, py + 7), t2)
    pl.paste(r2, (px, py), r2)
    pl.paste(b2, (px, py), b2)
    bg = Image.alpha_composite(bg, pl)

    tex_rgba = Image.new("RGBA", (W, H), (255, 250, 240, 0))
    tex_rgba.putalpha(tex.point(lambda v: max(0, min(30, int((255 - v) * 0.14)))))
    bg = Image.alpha_composite(bg, tex_rgba)
    return bg.convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", type=str, default="")
    args = ap.parse_args()

    body, rim, thick = person_layer()
    tex, vig = paper_texture(), vignette()
    os.makedirs(OUT_DIR, exist_ok=True)

    if args.still:
        for s in [int(x) for x in args.still.split(",")]:
            build_frame(s, FRAMES, body, rim, thick, tex, vig).save(f"/tmp/pc3_{s:02d}.png")
        print("stills ok")
        return

    tmp = os.path.join(OUT_DIR, "papercut_tmp.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
           "-crf", "29", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(FRAMES):
        p.stdin.write(np.asarray(build_frame(i, FRAMES, body, rim, thick, tex, vig), dtype=np.uint8).tobytes())
    p.stdin.close()
    p.wait()
    os.replace(tmp, os.path.join(OUT_DIR, "papercut.mp4"))
    build_frame(30, FRAMES, body, rim, thick, tex, vig).save(os.path.join(OUT_DIR, "papercut_still.jpg"), quality=88)
    print("papercut.mp4 done")


if __name__ == "__main__":
    main()
