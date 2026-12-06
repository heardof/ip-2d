#!/usr/bin/env python3
# comic / ink / lowpoly / clay 四条风格重做：修网点过密、水墨过淡过小、低多边形偏暗、黏土偏小偏暗
# 用法：python3 scripts/style_fix4.py [comic ink lowpoly clay]
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS, NF, CRF = 1080, 1920, 24, 52, 29
BASELINE, CHAR_H = 1792, 1552

def load(p): return Image.open(os.path.join(ROOT, p)).convert("RGBA")

def scale_rgba(im, size):
    return im.resize(size, Image.LANCZOS)

def paste(dst, src, x, y):
    x, y = int(x), int(y)
    W_, H_ = dst.size
    if x < 0 or y < 0 or x + src.width > W_ or y + src.height > H_:
        box = (max(0, x), max(0, y), min(W_, x + src.width), min(H_, y + src.height))
        src = src.crop((box[0] - x, box[1] - y, box[2] - x, box[3] - y))
        x, y = box[0], box[1]
    dst.alpha_composite(src, (x, y))

def alpha_outline(im, width=2, color=(18, 20, 26)):
    a = np.asarray(im.split()[-1])
    er = Image.fromarray(a).filter(ImageFilter.MinFilter(width * 2 + 1))
    edge = np.clip(a.astype(np.int16) - np.asarray(er, np.int16), 0, 255)
    edge = np.asarray(Image.fromarray(edge.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)))
    lay = Image.new("RGBA", im.size, color + (255,))
    lay.putalpha(Image.fromarray(edge))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(lay)
    out.alpha_composite(im)
    return out

# ---------------------------------------------------------------- 背景
def paper_bg(w, h, tone=(246, 243, 236), grain=9, seed=5):
    rng = np.random.default_rng(seed)
    base = np.array(tone, np.float32)[None, None, :].repeat(h, 0).repeat(w, 1)
    yy = np.linspace(-1, 1, h)[:, None, None]
    base += (yy * -6)
    n = rng.normal(0, grain, (h // 3, w // 3)).astype(np.float32)
    n = np.asarray(Image.fromarray(((n - n.min()) / (np.ptp(n) + 1e-6) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32)
    base += ((n - 128) * 0.32)[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

def dark_bg(w, h, top=(20, 30, 48), bottom=(9, 12, 18)):
    g = np.zeros((h, w, 3), np.float32)
    t = np.linspace(0, 1, h)[:, None, None]
    g[:] = np.array(top, np.float32) * (1 - t) + np.array(bottom, np.float32) * t
    return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

def halftone(w, h, pitch=22, dot=0.62):
    """网点屏：只在中间调用作乘法，pitch 22px 时点距约 4.4px @1080"""
    t = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(t)
    r = pitch * dot / 2
    for y in range(-pitch, h + pitch, pitch):
        for x in range(-pitch, w + pitch, pitch):
            ox = pitch // 2 if (y // pitch) % 2 else 0
            d.ellipse([x + ox - r, y - r, x + ox + r, y + r], fill=255)
    return t

# ---------------------------------------------------------------- 四种风格
def comic(raw):
    # 5 阶色 + 2px 墨线；网点只在暗部（< 130）出，点距 22px、点径 62%，脸上不再铺满
    im = ImageEnhance.Color(raw).enhance(1.35)
    im = ImageEnhance.Contrast(im).enhance(1.25)
    tone = im.convert("RGB").quantize(colors=6, method=Image.MEDIANCUT).convert("RGB")
    lum = np.asarray(tone.convert("L"), np.float32)
    ftone = np.asarray(tone, np.float32)
    ht = np.asarray(halftone(im.width, im.height, 26, 0.60), np.float32) / 255.0
    mask_dark = np.clip((130 - lum) / 130.0, 0, 1) ** 1.4          # 只在暗部
    a = np.asarray(im.split()[-1], np.float32) / 255.0
    # 网点把暗部再压 34%，形成可读的印刷灰阶，而不是糊满整张脸
    shade = 1.0 - 0.34 * mask_dark * (1.0 - ht) * a
    rgb = np.clip(ftone * shade[..., None], 0, 255).astype(np.uint8)
    out = Image.fromarray(rgb, "RGB").convert("RGBA")
    out.putalpha(im.split()[-1])
    return alpha_outline(out, 2, (24, 26, 34))

def ink(raw):
    # 提亮 + 抬高对比 + 墨线，避免"淡到发灰"；人物按 CHAR_H 加大
    im = ImageEnhance.Brightness(raw).enhance(1.10)
    im = ImageEnhance.Contrast(im).enhance(1.22)
    im = ImageEnhance.Color(im).enhance(0.82)
    gray = np.asarray(im.convert("L"), np.float32)
    spread = np.asarray(im, np.float32)
    # 墨色分染：暗部往墨青靠，亮部保纸白
    for i, c in enumerate((26, 34, 44)):
        spread[..., i] = spread[..., i] * 0.72 + (c * (1 - gray / 255) ** 1.8) * 0.34 + gray * 0.28
    rgb = np.clip(spread[..., :3], 0, 255).astype(np.uint8)
    out = Image.fromarray(rgb, "RGB").convert("RGBA")
    out.putalpha(im.split()[-1])
    out = alpha_outline(out, 3, (32, 36, 44))
    # 湿墨边缘：轮廓外一圈很淡的灰
    return out

def lowpoly(raw, seed=7):
    # 面片化：小三角块均值色 + 提亮 + 青色轮廓光，结构要能看清
    im = ImageEnhance.Brightness(raw).enhance(0.92)
    im = ImageEnhance.Contrast(im).enhance(1.30)
    im = ImageEnhance.Color(im).enhance(1.24)
    # 面片化后再回溶 40% 原图，保住眼睛与五官（纯面片会把脸糊成白块）
    small = im.resize((im.width // 11, im.height // 11), Image.BOX)
    facet = small.resize(im.size, Image.NEAREST)
    facet = Image.blend(facet.convert("RGB"), im.convert("RGB"), 0.40)
    facet = facet.filter(ImageFilter.GaussianBlur(0.5)).convert("RGBA")
    facet.putalpha(im.split()[-1])
    # 冷青轮廓光（只在 alpha 边缘外 3px）
    a = np.asarray(im.split()[-1], np.float32)
    di = Image.fromarray(np.clip(255 - a, 0, 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))
    ringm = np.clip(np.asarray(di, np.float32) - (255 - a), 0, 255)
    ring = Image.new("RGBA", im.size, (96, 200, 232, 255))
    ring.putalpha(Image.fromarray(np.clip(ringm * 0.85, 0, 255).astype(np.uint8)))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(ring)
    out.alpha_composite(facet)
    return out

def clay(raw):
    im = ImageEnhance.Brightness(raw).enhance(1.22)
    im = ImageEnhance.Color(im).enhance(1.14)
    im = ImageEnhance.Contrast(im).enhance(0.96)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    # 手捏感：极轻的凹凸光照（左上偏亮、右下偏暗）
    arr = np.asarray(im, np.float32)
    hh, ww = arr.shape[:2]
    yy, xx = np.mgrid[0:hh, 0:ww]
    light = (1.0 - ((xx / ww - 0.32) ** 2 + (yy / hh - 0.22) ** 2) * 0.55)
    arr[..., :3] = np.clip(arr[..., :3] * light[..., None] ** 0.85, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")

# ---------------------------------------------------------------- 合成与出片
def build(style):
    raw = load("assets/styles/raw/%s.png" % style)
    # 统一人物高度与基线（整数对齐）
    s = CHAR_H / raw.height
    cw = int(round(raw.width * s))
    body = scale_rgba(raw, (cw, CHAR_H))
    if style == "comic":
        ch = comic(body); bg = paper_bg(W, H, (245, 242, 235), 7, 3)
    elif style == "ink":
        ch = ink(body); bg = paper_bg(W, H, (238, 234, 224), 11, 9)
        # 淡墨远山 + 朱红印章
        # 远山：单独一层画两道坡再大半径虚化，避免出现横向硬边灰板
        hills = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dh = ImageDraw.Draw(hills)
        for i, (yy, al) in enumerate(((1730, 34), (1790, 46))):
            dh.polygon([(-120, H), (-120, yy + 26 + i * 22), (W // 2, yy), (W + 120, yy + 40), (W + 120, H)],
                       fill=(76, 86, 92, al))
        bg.alpha_composite(hills.filter(ImageFilter.GaussianBlur(38)))
        bg = bg.filter(ImageFilter.GaussianBlur(2))
        seal = Image.new("RGBA", (86, 86), (0, 0, 0, 0))
        ds = ImageDraw.Draw(seal)
        ds.rounded_rectangle([0, 0, 85, 85], 6, fill=(168, 46, 40, 235))
        ds.rectangle([12, 12, 73, 73], outline=(238, 230, 220, 255), width=3)
        from PIL import ImageFont
        f = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 44)
        ds.text((22, 14), "盐", font=f, fill=(245, 238, 228, 255))
        bg.alpha_composite(seal, (W - 86 - 56, 96))
    elif style == "lowpoly":
        ch = lowpoly(body); bg = dark_bg(W, H)
    else:
        ch = clay(body); bg = paper_bg(W, H, (228, 226, 224), 6, 12)
        # 暖光角
        warm = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dw = ImageDraw.Draw(warm)
        dw.ellipse([-500, -700, 1100, 500], fill=(255, 226, 190, 30))
        warm = warm.filter(ImageFilter.GaussianBlur(120))
        bg.alpha_composite(warm)

    cx = W // 2
    frame_dir = "/tmp/st_%s" % style
    os.makedirs(frame_dir, exist_ok=True)
    for n in range(NF):
        t = n / FPS
        br = 1.0 + 0.006 * math.sin(2 * math.pi * t / 3.0 - math.pi / 2)
        jx = jy = 0
        if style == "clay":                      # 定格微抖动（2 帧一拍）
            jx = (1 if (n // 2) % 2 else -1); jy = (1 if (n // 6) % 2 else 0)
        canvas = bg.copy()
        h2 = int(round(CHAR_H * br))
        w2 = int(round(cw * br))
        lay = scale_rgba(ch, (w2, h2))
        # 软影
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([cx - 300, BASELINE - 26, cx + 300, BASELINE + 30],
                                   fill=(0, 0, 0, 46 if style != "comic" else 30))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(26)))
        paste(canvas, lay, cx - w2 // 2 + jx, BASELINE - h2 + jy)
        canvas.convert("RGB").save(os.path.join(frame_dir, "%04d.png" % n))
    return frame_dir

def encode(frame_dir, out):
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS),
                    "-i", os.path.join(frame_dir, "%04d.png"),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", str(CRF),
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)

def main():
    styles = sys.argv[1:] or ["comic", "ink", "lowpoly", "clay"]
    for st in styles:
        d = build(st)
        out = os.path.join(ROOT, "assets/styles/clips/%s.mp4" % st)
        encode(d, out)
        Image.open(os.path.join(d, "0026.png")).save(
            os.path.join(ROOT, "assets/styles/clips/%s_still.jpg" % st), quality=90)
        print("done:", st, round(os.path.getsize(out) / 1024), "KB")

if __name__ == "__main__":
    main()
