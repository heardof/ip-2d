#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
开场 v4 生成器（3.0s / 72 帧 / 24fps）
- A（少年版）与 B（Q 版），9:16 (1080x1920) 与 16:9 (1920x1080)
- 结构：人物滑入 → 挥手 + 花字 → 光带从左擦除（羽化 + 辉光 + 光丝）→ 内容卡
- 修复 v3 三处硬伤：光带是无辉光的硬竖线、人物被竖线切断、花字残留

用法：
  python3 scripts/make_opening.py                # 渲染四版并编码
  python3 scripts/make_opening.py --only A:9x16  # 只渲一版
  python3 scripts/make_opening.py --still 58,66,69  # 只导出指定帧到 /tmp/op_preview
"""
import os, sys, math, subprocess, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W_H, W_V = (1920, 1080), (1080, 1920)
INK = (14, 17, 22)
PAPER = (242, 245, 248)
MIST = (201, 216, 232)
PURPLE = (138, 127, 214)
FPS = 24
NFRAMES = 72
F_SANS = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
F_SANS_M = "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc"
F_SANS_L = "/usr/share/fonts/opentype/noto/NotoSansCJK-Light.ttc"
F_SANS_BLK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
F_SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-SemiBold.ttc"
SC = 2  # TTC 内简体中文索引


def font(path, size):
    return ImageFont.truetype(path, size, index=SC)


def ease_out_cubic(p):
    p = min(max(p, 0.0), 1.0)
    return 1 - (1 - p) ** 3


def ease_in_out(p):
    p = min(max(p, 0.0), 1.0)
    return p * p * (3 - 2 * p)


def smoothstep(a, b, x):
    if b == a:
        return 1.0 if x >= b else 0.0
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def resize_rgba(im, size):
    """预乘 alpha 缩放，避免透明边缘出白边/黑边"""
    im = im.convert("RGBA")
    a = np.asarray(im, dtype=np.float32)
    rgb = a[..., :3] * (a[..., 3:4] / 255.0)
    pim = Image.fromarray(np.dstack([rgb, a[..., 3:4]]).astype(np.uint8), "RGBA")
    pim = pim.resize(size, Image.LANCZOS)
    b = np.asarray(pim, dtype=np.float32)
    alpha = b[..., 3:4] / 255.0
    rgb2 = np.where(alpha > 1e-4, b[..., :3] / np.maximum(alpha, 1e-4), 0)
    out = np.dstack([np.clip(rgb2, 0, 255), b[..., 3:4]]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def paste_at(dst, src, x, y):
    """支持负偏移的 alpha 合成"""
    if src.mode != "RGBA":
        src = src.convert("RGBA")
    W, H = dst.size
    sw, sh = src.size
    sx0 = max(0, -x)
    sy0 = max(0, -y)
    sx1 = min(sw, W - x)
    sy1 = min(sh, H - y)
    if sx1 <= sx0 or sy1 <= sy0:
        return
    crop = src.crop((sx0, sy0, sx1, sy1))
    dst.alpha_composite(crop, (x + sx0, y + sy0))


def load_asset(path):
    return Image.open(os.path.join(ROOT, path)).convert("RGBA")


def make_bg(size, seed=7):
    W, H = size
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx, ny = xx / W, yy / H
    # 中央略亮、四角压暗的冷灰底
    r = np.sqrt((nx - 0.55) ** 2 + (ny - 0.42) ** 2)
    base = 1.0 - np.clip((r - 0.3) * 0.55, 0, 0.35)
    img = np.stack([base * INK[0] + 9, base * INK[1] + 9, base * INK[2] + 12], -1)
    # 低频噪点（静态，不逐帧跳）
    small = rng.normal(0, 1, (H // 24, W // 24)).astype(np.float32)
    low = np.asarray(Image.fromarray(((small - small.min()) / (np.ptp(small) + 1e-6) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32)
    img += (low[..., None] - 120) * 0.055
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


def gradient_line(width, thick, alpha_max, vertical=False):
    arr = np.zeros((width, thick, 4) if vertical else (thick, width, 4), np.uint8)
    fade = (np.linspace(1.0, 0.0, width)[:, None] if vertical else np.linspace(1.0, 0.0, width)[None, :])
    arr[..., 0] = PURPLE[0]
    arr[..., 1] = PURPLE[1]
    arr[..., 2] = PURPLE[2]
    arr[..., 3] = (fade * alpha_max).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def text_layer(text, fnt, fill, shadow=None):
    """把文字画成紧凑 RGBA 图层；shadow=(r,g,b,a,dx,dy,blur) 为柔和投影"""
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bb = probe.textbbox((0, 0), text, font=fnt)
    w, h = max(bb[2] - bb[0], 1), max(bb[3] - bb[1], 1)
    pad = 80
    W, H = w + pad * 2, h + pad * 2
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).text((pad - bb[0], pad - bb[1]), text, font=fnt, fill=255)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if shadow:
        r, g, b, a, dx, dy, blur = shadow
        sm = mask.filter(ImageFilter.GaussianBlur(blur))
        sm = Image.eval(sm, lambda v: int(v * a / 255))
        black = Image.new("RGBA", (W, H), (r, g, b, 255))
        black.putalpha(sm)
        im.alpha_composite(black, (int(dx), int(dy)))
    colored = Image.new("RGBA", (W, H), fill)
    colored.putalpha(mask)
    im.alpha_composite(colored)
    return im, (pad - bb[0], pad - bb[1])


def put_text(dst, pos, text, fnt, fill, alpha=255, shadow=None):
    im, off = text_layer(text, fnt, fill, shadow=shadow)
    if alpha < 255:
        arr = np.asarray(im, np.float32)
        arr[..., 3] *= alpha / 255.0
        im = Image.fromarray(arr.astype(np.uint8), "RGBA")
    paste_at(dst, im, int(pos[0]) - off[0], int(pos[1]) - off[1])


def text_w(text, fnt):
    return ImageDraw.Draw(Image.new("RGBA", (1, 1))).textbbox((0, 0), text, font=fnt)[2]


# ---------------------------------------------------------------- 人物层
class Char:
    def __init__(self, who, size, height, cx, baseline, center=None):
        self.who = who
        self.size = size
        self.height = height
        self.cx = cx
        self.baseline = baseline
        self.center = center

    def left_edge(self):
        if not hasattr(self, "_le"):
            im = load_asset(f"assets/ip_{self.who}/base.png")
            a = np.asarray(im)[..., 3]
            xs = np.where(a.max(axis=0) > 12)[0]
            s = self.height / im.size[1]
            self._le = self.cx - im.size[0] * s / 2 + xs.min() * s
        return self._le

    def place(self, im):
        mw, mh = im.size
        s = self.height / mh
        return resize_rgba(im, (int(round(mw * s)), int(round(mh * s))))

    def draw(self, canvas, pose="base", breathe=1.0, blink=False, alpha=255, dx=0, dy=0):
        who = self.who
        if pose == "wave":
            im = load_asset(f"assets/ip_{who}/gestures/wave.png")
        elif blink and who == "b":
            im = load_asset("assets/ip_b/eyes_closed.png")
        else:
            im = load_asset(f"assets/ip_{who}/base.png")
        h = int(round(self.height * breathe))
        mw, mh = im.size
        s = h / mh
        im2 = resize_rgba(im, (int(round(mw * s)), h))
        layer = Image.new("RGBA", self.size, (0, 0, 0, 0))
        x = int(round(self.cx + dx - im2.width / 2))
        y = int(round(self.baseline + dy - h))
        paste_at(layer, im2, x, y)
        if blink and who == "a":
            patch = load_asset(f"assets/ip_a/p_blink.png")
            p2 = resize_rgba(patch, (int(round(mw * s)), h))
            paste_at(layer, p2, x, y)
        if alpha < 255:
            a = np.asarray(layer, np.float32)
            a[..., 3] *= alpha / 255.0
            layer = Image.fromarray(a.astype(np.uint8), "RGBA")
        canvas.alpha_composite(layer)


def ground_shadow(canvas, cx, baseline, w, alpha):
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    d.ellipse([cx - w // 2, baseline - 18, cx + w // 2, baseline + 26], fill=(0, 0, 0, alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(26))
    canvas.alpha_composite(sh)


# ---------------------------------------------------------------- 光带
def build_band_streaks(W, H, seed=3):
    rng = np.random.default_rng(seed)
    tex = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(tex)
    for _ in range(26):
        y = int(rng.uniform(0, H))
        ln = int(rng.uniform(W * 0.06, W * 0.35))
        a = int(rng.uniform(18, 46))
        d.line([(0, y), (ln, y)], fill=(222, 234, 255, a), width=int(rng.uniform(1, 3)))
    return tex.filter(ImageFilter.GaussianBlur(4))


_STREAK_CACHE = {}


def _quad(band_x, half_w, W, H, slope):
    xt, xb = band_x - slope * H / 2, band_x + slope * H / 2
    return [(xt - half_w, 0), (xt + half_w, 0), (xb + half_w, H), (xb - half_w, H)]


def draw_band(canvas, band_x, W, H, alpha=1.0, slope=0.10):
    """垂直光带：亮核 + 双层辉光 + 横向光丝（叠加发光）"""
    if band_x < -400 or band_x > W + 400:
        return
    glow = Image.new("RGB", canvas.size, (0, 0, 0))
    mask = Image.new("L", canvas.size, 0)
    d = ImageDraw.Draw(mask)
    # 最外层冷雾
    d.polygon(_quad(band_x, 170, W, H, slope), fill=int(30 * alpha))
    wide = mask.filter(ImageFilter.GaussianBlur(150))
    mask1 = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(mask1).polygon(_quad(band_x, 96, W, H, slope), fill=int(70 * alpha))
    halo = mask1.filter(ImageFilter.GaussianBlur(80))
    mask2 = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(mask2).polygon(_quad(band_x, 62, W, H, slope), fill=int(120 * alpha))
    mid = mask2.filter(ImageFilter.GaussianBlur(46))
    mask3 = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(mask3).polygon(_quad(band_x, 26, W, H, slope), fill=int(165 * alpha))
    inner = mask3.filter(ImageFilter.GaussianBlur(18))
    mask4 = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(mask4).polygon(_quad(band_x, 10, W, H, slope), fill=int(210 * alpha))
    core = mask4.filter(ImageFilter.GaussianBlur(8))

    tint = Image.new("RGB", canvas.size, (232, 241, 255))
    out = np.asarray(canvas, np.float32).copy()
    for m, strength in ((wide, 0.4), (halo, 0.55), (mid, 0.8), (inner, 0.95), (core, 1.0)):
        a = np.asarray(m, np.float32)[..., None] / 255.0 * strength
        out = out + (np.asarray(tint, np.float32) - out) * np.clip(a, 0, 1)
    # 光丝：随光带平移，固定纹理不闪
    key = (W, H)
    if key not in _STREAK_CACHE:
        _STREAK_CACHE[key] = build_band_streaks(int(W * 0.5), H)
    streak = _STREAK_CACHE[key].copy()
    a = np.asarray(streak, np.float32)
    a[..., 3] *= 0.9 * alpha
    streak = Image.fromarray(a.astype(np.uint8), "RGBA")
    layer = Image.new("RGB", canvas.size, (0, 0, 0))
    layer.paste(streak, (int(band_x - W * 0.32), 0), streak)
    out = np.clip(out + np.asarray(layer, np.float32) * 0.9, 0, 255)
    canvas.paste(Image.fromarray(out.astype(np.uint8), "RGB"), (0, 0))


# ---------------------------------------------------------------- 内容卡
ROWS = [("家常菜", 1200), ("外卖", 1800), ("加工食品", 2400)]


def card_layer(size, portrait, t, intro_alpha=1.0, bar_t=1.0):
    """内容卡：竖屏文字压左上、条形图竖排；横屏文字压左下、条形图放右侧"""
    W, H = size
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if portrait:
        mx, top = 110, 150
        ep = font(F_SANS_M, 30)
        title = font(F_SERIF, 92 if portrait else 86)
        sub = font(F_SANS, 42)
        f_lab, f_val = font(F_SANS, 42), font(F_SANS, 36)
        row_y = [700, 850, 1000]
        bar_x, bar_max = 110, 430
        max_val = 2400
        quote_y = 1720
    else:
        mx, top = 110, 92
        ep = font(F_SANS_M, 30)
        title = font(F_SERIF, 104)
        sub = font(F_SANS, 40)
        f_lab, f_val = font(F_SANS, 36), font(F_SANS, 30)
        row_y = [390, 520, 650]
        bar_x, bar_max = 1120, 520
        max_val = 2400
        quote_y = 915

    # EP + 标题（上滑 + 淡入）
    dy = int(round((1 - intro_alpha) * 22))
    title_text = "钠，藏在哪儿"
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    tbb = probe.textbbox((0, 0), title_text, font=title)
    t_w, t_h = tbb[2] - tbb[0], tbb[3] - tbb[1]
    put_text(im, (mx, top + dy), "EP.01", ep, MIST + (255,), alpha=int(200 * intro_alpha))
    put_text(im, (mx, top + 62 + dy), title_text, title, PAPER + (255,),
             alpha=int(255 * intro_alpha), shadow=(0, 0, 0, 110, 4, 6, 16))
    # 紫色下划渐变线（贴标题下缘，长度随标题）
    line_y = top + 62 + t_h + 26 + dy
    im.alpha_composite(gradient_line(int(t_w), 4, 200 * intro_alpha), (mx, line_y))
    put_text(im, (mx, line_y + 24), "一份外卖 · 约 1,800 mg 钠", sub,
             MIST + (255,), alpha=int(215 * intro_alpha))

    # 条形图
    for i, (label, val) in enumerate(ROWS):
        y = row_y[i]
        put_text(im, (bar_x, y), label, f_lab, PAPER + (255,), alpha=int(235 * intro_alpha))
        target = int(bar_max * val / max_val)
        w = max(8, int(round(target * min(1.0, max(0.0, bar_t * 1.35 - i * 0.06)))))
        bar_top = y + (46 if portrait else 42)
        bar_h = 40 if portrait else 34
        # 圆角条 + 微渐变
        bar = Image.new("RGBA", (w, bar_h), (0, 0, 0, 0))
        dd = ImageDraw.Draw(bar)
        dd.rounded_rectangle([0, 0, w - 1, bar_h - 1], radius=bar_h // 2, fill=(232, 238, 246, 255))
        arr = np.asarray(bar, np.float32)
        ramp = np.linspace(1.0, 0.86, bar_h)[:, None, None]
        arr[..., :3] *= ramp
        bar = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
        im.alpha_composite(bar, (bar_x, bar_top))
        put_text(im, (bar_x + target + 18, bar_top + (2 if portrait else -4)), f"{val:,} mg", f_val,
                 PAPER + (255,), alpha=int(210 * intro_alpha) if bar_t >= 0.98 else 0)
    # 中段留白补一块核心数字（原来 1040–1720 之间近 700px 空白）
    ny = 1120 if portrait else 646
    nbig = font(F_SERIF, 148 if portrait else 120)
    nunit = font(F_SANS_M, 44 if portrait else 38)
    ncap = font(F_SANS, 38 if portrait else 32)
    put_text(im, (mx, ny), "10.5", nbig, PAPER + (255,), alpha=int(250 * intro_alpha),
             shadow=(0, 0, 0, 110, 4, 6, 16))
    nw = text_w("10.5", nbig)
    put_text(im, (mx + nw + 20, ny + (86 if portrait else 70)), "克 / 每天", nunit, MIST + (255,),
             alpha=int(220 * intro_alpha))
    im.alpha_composite(gradient_line(int(nw), 4, 190 * intro_alpha), (mx, ny + (186 if portrait else 150)))
    put_text(im, (mx, ny + (204 if portrait else 168)), "推荐值 5 克 · 一天吃进约 2 倍", ncap, MIST + (255,),
             alpha=int(200 * intro_alpha))

    # 底部口播
    qa = int(225 * intro_alpha)
    d.rectangle([mx, quote_y + 6, mx + 4, quote_y + 74], fill=PURPLE + (qa,))
    put_text(im, (mx + 18, quote_y), "今天这期，不放盐。", font(F_SANS, 54 if portrait else 48),
             MIST + (255,), alpha=qa)
    return im


# ---------------------------------------------------------------- 场景文字
def scene_text(im, size, portrait, alpha_title, title_line_w, alpha_info):
    W, H = size
    if portrait:
        tx, ty = 112, 252
        title_size, info_size, sub_size = 56, 52, 34
        ix, iy = 112, 1576
    else:
        tx, ty = 112, 84
        title_size, info_size, sub_size = 62, 54, 36
        ix, iy = 112, 742
    tfont = font(F_SANS_BLK, title_size)
    ty -= int(round(8 * (1 - alpha_title))) if alpha_title > 0 else 0
    if os.environ.get("OP_FLAT") == "1":
        put_text(im, (tx, ty), "吃饭不放盐", tfont, PAPER + (255,), alpha=int(240 * alpha_title),
                 shadow=(0, 0, 0, 130, 4, 6, 18))
        if title_line_w > 0:
            lw = int(300 * title_line_w)
            im.alpha_composite(gradient_line(max(lw, 1), 3, 210 * alpha_title), (tx, ty + title_size + 22))
    else:
        # 花字竖排（style-bible：标题竖排、右对齐、一次只出现一行）
        step = title_size + 20
        col_h = step * 5 - 20
        cw_max = 0
        for i, c in enumerate("吃饭不放盐"):
            w_ = text_w(c, tfont)
            cw_max = max(cw_max, w_)
            put_text(im, (tx + cw_max - w_, ty + i * step), c, tfont, PAPER + (255,),
                     alpha=int(240 * alpha_title), shadow=(0, 0, 0, 130, 4, 6, 18))
        if title_line_w > 0:
            lh = int(col_h * title_line_w)
            im.alpha_composite(gradient_line(max(lh, 1), 3, 210 * alpha_title, vertical=True),
                               (tx + cw_max + 20, ty))
    # 左下数据
    d = ImageDraw.Draw(im)
    d.rectangle([ix, iy + 8, ix + 4, iy + 96], fill=PURPLE + (int(210 * alpha_info),))
    put_text(im, (ix + 18, iy), "每天 10.5 克盐", font(F_SANS_BLK, info_size), PAPER + (255,),
             alpha=int(235 * alpha_info), shadow=(0, 0, 0, 110, 3, 5, 15))
    put_text(im, (ix + 18, iy + (102 if portrait else 92)), "是推荐值的 2 倍", font(F_SANS_M, sub_size),
             MIST + (255,), alpha=int(210 * alpha_info))


# ---------------------------------------------------------------- 帧合成
class Opening:
    def __init__(self, who, portrait):
        self.who = who
        self.portrait = portrait
        self.size = W_V if portrait else W_H
        self.W, self.H = self.size
        if portrait:
            if who == "a":
                ch = Char(who, self.size, 1500, 762, 1790)
            else:
                ch = Char(who, self.size, 1500, 762, 1800)
        else:
            if who == "a":
                ch = Char(who, self.size, 968, 1395, 1030)
            else:
                ch = Char(who, self.size, 985, 1385, 1036)
        self.ch = ch
        self.bg = make_bg(self.size, seed=7 if who == "a" else 11)
        self.card = card_layer(self.size, portrait, 0)

    def frame(self, n):
        t = n / FPS
        W, H = self.size
        # 时间轴
        ENTRY_END = 0.52
        T_IN = 0.62          # 花字入场
        WAVE_IN, WAVE_OUT = 0.80, 1.85
        INFO_IN = 1.34
        W0, W1 = 2.16, 2.50  # 光带擦除（整条压到 3.0s）
        # 入场
        p = ease_out_cubic(t / ENTRY_END)
        dx = int(round((1 - p) * (560 if self.portrait else 640)))
        entry_a = 255 if t > 0.18 else int(255 * t / 0.18)
        # 呼吸
        breathe = 1.0 + 0.009 * math.sin(2 * math.pi * t / 3.2 - math.pi / 2)
        # 眨眼
        blink = any(abs(n - b) <= 2 for b in (6, 40, 62))
        # 挥手姿态交叉
        # 姿态硬切换：手势层是整身重绘，交叉淡化会在中段露出母版旧手（叠手幻影）
        wave_a = 1.0 if (WAVE_IN <= t <= WAVE_OUT) else 0.0
        # 擦除进度
        wipe = smoothstep(W0, W1, t)
        band_x = -120 + (W + 320) * wipe

        canvas = self.bg.convert("RGBA")
        shadow_a = int(70 * (p if t < W0 else max(0.0, 1 - (t - W0) / 0.25)))
        ground_shadow(canvas, int(self.ch.cx + dx), self.ch.baseline + 6, int(self.ch.height * 0.34), shadow_a)

        # 人物：光带未到达前先溶解，避免竖向硬切
        char_fade = 1.0
        if t >= W0:
            left = self.ch.left_edge()
            end = left - 90
            char_fade = 1 - smoothstep(end - 430, end, band_x)
        char_dx = dx + int(round(34 * (1 - char_fade)))
        if char_fade > 0.02:
            if wave_a > 0.02:
                base_canvas = Image.new("RGBA", self.size, (0, 0, 0, 0))
                self.ch.draw(base_canvas, "base", breathe, blink, int(255 * char_fade), char_dx)
                wave_canvas = Image.new("RGBA", self.size, (0, 0, 0, 0))
                self.ch.draw(wave_canvas, "wave", breathe, False, int(255 * wave_a * char_fade), char_dx)
                canvas.alpha_composite(base_canvas)
                canvas.alpha_composite(wave_canvas)
            else:
                self.ch.draw(canvas, "base", breathe, blink, int(255 * char_fade), char_dx)

        # 场景文字（随光带一起化掉，避免残留到内容卡）
        ta = 1.0 if t < W0 else 1 - smoothstep(band_x - 140, band_x + 10, (0 if self.portrait else 0))
        title_a = smoothstep(T_IN, T_IN + 0.18, t) * (1 - smoothstep(W0 - 0.16, W0 - 0.02, t))
        title_w = ease_out_cubic((t - T_IN) / 0.34)
        info_a = smoothstep(INFO_IN, INFO_IN + 0.22, t) * (1 - smoothstep(W0 - 0.18, W0 - 0.03, t))
        sc = Image.new("RGBA", self.size, (0, 0, 0, 0))
        scene_text(sc, self.size, self.portrait, title_a, title_w, info_a)
        canvas.alpha_composite(sc)

        # 内容卡：从左被光带揭开
        if wipe > 0:
            card = card_layer(self.size, self.portrait, t,
                              intro_alpha=0.92 + 0.08 * smoothstep(W1, W1 + 0.16, t),
                              bar_t=1.0)
            # 左侧先露、右侧仍压暗；羽化带让边缘不是一条硬线
            yy = np.arange(H, dtype=np.float32)[:, None]
            edge_x = band_x + 0.10 * (yy - H / 2) - 58
            reveal = np.clip((np.arange(W, dtype=np.float32)[None, :] - edge_x) / 56.0, 0, 1)
            scene_a = np.asarray(canvas, np.float32)
            scene_a[..., :3] = np.asarray(canvas.convert("RGB"), np.float32)
            sa = np.asarray(canvas.split()[-1], np.float32)
            sa *= reveal
            scene_a[..., 3] = sa
            scene = Image.fromarray(np.clip(scene_a, 0, 255).astype(np.uint8), "RGBA")
            base = self.bg.convert("RGBA")
            base.alpha_composite(card)
            base.alpha_composite(scene)
            if os.environ.get("OP_DEBUG"):
                card.save("/tmp/op_preview/dbg_layer_card.png")
                scene.save("/tmp/op_preview/dbg_layer_scene.png")
                base.save("/tmp/op_preview/dbg_layer_base.png")
            canvas = base.convert("RGB")
        else:
            canvas = canvas.convert("RGB")

        if wipe > 0:
            draw_band(canvas, band_x, W, H, alpha=min(1.0, 1.6 * math.sin(math.pi * min(wipe, 1.0))))
        return canvas

    def render(self, outdir, stills=None):
        if outdir:
            os.makedirs(outdir, exist_ok=True)
        if stills is not None:
            os.makedirs("/tmp/op_preview", exist_ok=True)
            for n in stills:
                self.frame(n).save(f"/tmp/op_preview/{self.who}_{'9x16' if self.portrait else '16x9'}_{n:02d}.png")
            return
        for n in range(NFRAMES):
            self.frame(n).save(os.path.join(outdir, f"f{n:04d}.png"))
        return outdir


def encode(frames, out):
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
        "-i", os.path.join(frames, "f%04d.png"),
        "-c:v", "libx264", "-preset", "slow", "-crf", "29",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", out,
    ], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--still", default="")
    ap.add_argument("--out", default=os.path.join(ROOT, "assets/opening/v3"))
    a = ap.parse_args()
    stills = [int(x) for x in a.still.split(",") if x.strip()] if a.still else None
    combos = [("a", True, "A", "9x16"), ("b", True, "B", "9x16"),
              ("a", False, "A", "16x9"), ("b", False, "B", "16x9")]
    for who, portrait, tag, ratio in combos:
        key = f"{tag}:{ratio}"
        if a.only and key != a.only:
            continue
        op = Opening(who, portrait)
        if stills:
            op.render("", stills)
            print("still:", key)
        else:
            tmp = f"/tmp/op_{who}_{ratio}"
            op.render(tmp)
            out = os.path.join(a.out, f"{tag}_open_3s_{ratio}.mp4")
            encode(tmp, out)
            print("done:", out, round(os.path.getsize(out) / 1024))


if __name__ == "__main__":
    main()
