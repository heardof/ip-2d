#!/usr/bin/env python3
# 片尾 3.5s：人物 + 「少盐，多味。」+ 落款 + 品牌角标，竖/横双版；1080×1920 / 1920×1080，底色 #0E1116，crf 29
import os, sys, math, argparse, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import make_opening as mo   # 复用字体、Char、背景、文字、地面阴影

FPS = mo.FPS            # 24
DUR = 3.5
NFRAMES = int(FPS * DUR)   # 84

def canvas_size(portrait):
    return (1080, 1920) if portrait else (1920, 1080)

def safe_paste(dst, im, x, y):
    x, y = int(round(x)), int(round(y))
    W, H = dst.size
    src = im
    sx = sy = 0
    if x < 0: sx, x = -x, 0
    if y < 0: sy, y = -y, 0
    if x + src.width - sx > W: src = src.crop((sx, sy, sx + (W - x), sy + (H - y)))
    elif y + src.height - sy > H: src = src.crop((sx, sy, sx + src.width, sy + (H - y)))
    elif sx or sy: src = src.crop((sx, sy, src.width, src.height))
    dst.alpha_composite(src, (x, y)) if src.mode == "RGBA" else dst.paste(src, (x, y))

def build(portrait, who="a"):
    W, H = canvas_size(portrait)
    bg = mo.make_bg((W, H), seed=23).convert("RGBA")
    if portrait:
        if who == "a":
            ch = mo.Char(who, (W, H), 1080, 540, 1830)
        else:
            ch = mo.Char(who, (W, H), 1180, 540, 1840)   # Q 版头身比大，放大到 1180
        t_size, s_size = 120, 52
        t_y, s_y = 292, 514
        t_x = (W - 0) // 2
        align = "center"
    else:
        if who == "a":
            ch = mo.Char(who, (W, H), 860, 470, 1040)
        else:
            ch = mo.Char(who, (W, H), 780, 440, 1034)
        t_size, s_size = 104, 46
        t_y, s_y = 352, 522
        t_x = 1010
        align = "left"

    f_t = mo.font(mo.F_SERIF, t_size)
    f_s = mo.font(mo.F_SANS_M, s_size)

    title, title_off = mo.text_layer("少盐，多味。", f_t, (242, 245, 248, 255),
                                    shadow=(6, 10, 18, 200, 0, 6, 18))
    sub, sub_off = mo.text_layer("我是吃饭不放盐 · 下期见", f_s, (201, 216, 232, 255),
                                shadow=(6, 10, 18, 180, 0, 5, 14))
    mark = mo.load_asset("assets/branding/avatar_mark.png")
    mark = mo.resize_rgba(mark, (92, 92))

    frames_dir = "/tmp/closing_%s_%s" % (who, "9x16" if portrait else "16x9")
    os.makedirs(frames_dir, exist_ok=True)
    for n in range(NFRAMES):
        t = n / FPS
        canvas = bg.copy()

        # 人物：自下淡入 + 轻微呼吸；收尾整体压暗
        ent = mo.ease_out_cubic(min(1.0, t / 0.55))
        dy = int(round((1 - ent) * 46))
        char_a = int(255 * min(1.0, t / 0.55))
        br = 1.0 + 0.008 * math.sin(2 * math.pi * t / 3.2 - math.pi / 2)
        blink = any(abs(n - b) <= 2 for b in (18, 46, 70))
        sh_a = int(64 * min(1.0, t / 0.55))
        mo.ground_shadow(canvas, ch.cx, ch.baseline + 6, int(ch.height * 0.34), sh_a)
        if char_a > 4:
            ch.draw(canvas, "base", br, blink, char_a, 0, dy)

        # 文字：先标题后落款，都是上浮淡入
        ta = mo.smoothstep(0.34, 0.62, t)
        ty = int(round(t_y + 18 * (1 - mo.ease_out_cubic(min(1.0, t / 0.62)))))
        sa = mo.smoothstep(0.92, 1.20, t)
        sp = mo.ease_out_cubic(min(1.0, max(0.0, (t - 0.92) / 0.30)))
        sy = int(round(s_y + 14 * (1 - sp)))
        ba = mo.smoothstep(0.60, 0.92, t)   # 品牌章随标题一起亮

        def put(layer, alpha, target_y):
            if alpha <= 0: return layer
            lay = layer.copy()
            a = np.asarray(lay, np.float32); a[..., 3] *= alpha
            return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")

        if ta > 0:
            tl = put(title, ta, ty)
            tw = tl.width - title_off[0] * 2
            x = int((W - tw) // 2 - title_off[0]) if align == "center" else t_x - title_off[0]
            safe_paste(canvas, tl, x, ty - title_off[1])
        if sa > 0:
            sl = put(sub, sa, sy)
            sw = sl.width - sub_off[0] * 2
            x = int((W - sw) // 2 - sub_off[0]) if align == "center" else t_x - sub_off[0]
            safe_paste(canvas, sl, x, sy - sub_off[1])
        if ba > 0:
            ml = put(mark, ba, 0)
            safe_paste(canvas, ml, W - 92 - (52 if portrait else 64), 56 if portrait else 48)

        # 收尾 2.95–3.5s 渐隐到背景（留 0.2s 尾巴给画外音）
        out_a = 1 - mo.smoothstep(2.95, 3.45, t)
        if out_a < 1:
            canvas = bg.copy() if out_a <= 0 else Image.blend(bg, canvas, out_a)
        canvas.convert("RGB").save(os.path.join(frames_dir, "%04d.png" % n))
    return frames_dir, (W, H)

def encode(frames_dir, out, size):
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS),
           "-i", os.path.join(frames_dir, "%04d.png"),
           "-vf", "scale=%d:%d:flags=lanczos" % size,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "29",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--still", default="")
    ap.add_argument("--who", default="ab")
    ap.add_argument("--out", default=os.path.join(ROOT, "assets/closing"))
    a = ap.parse_args()
    stills = [int(x) for x in a.still.split(",") if x.strip()] if a.still else None
    os.makedirs(a.out, exist_ok=True)
    combos = [("a", "A", True, "9x16"), ("a", "A", False, "16x9"),
              ("b", "B", True, "9x16"), ("b", "B", False, "16x9")]
    for who, tag, portrait, ratio in combos:
        if who not in a.who: continue
        key = f"{tag}:{ratio}"
        if a.only and key != a.only: continue
        d, size = build(portrait, who)
        name = f"closing_{ratio}.mp4" if tag == "A" else f"closing_B_{ratio}.mp4"
        out = os.path.join(a.out, name)
        encode(d, out, size)
        print("done:", out, round(os.path.getsize(out) / 1024), "KB", NFRAMES, "frames")
        if stills:
            for n in stills:
                Image.open(os.path.join(d, "%04d.png" % n)).save(os.path.join(a.out, f"still_{ratio}_{n}.jpg"), quality=90)

if __name__ == "__main__":
    main()
