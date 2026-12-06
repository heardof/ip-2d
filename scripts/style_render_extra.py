#!/usr/bin/env python3
# 三种补充风格样片：沙动画 / VHS / 蜡笔手绘
# 用法：python3 make_styles3.py [styles...]
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, N = 1080, 1920, 24, 52
RAW = 'assets/styles/raw'
OUT = 'assets/styles/clips'
TMP = '/tmp/styles3'

def load_base(name):
    im = Image.open(os.path.join(RAW, f'{name}.png')).convert('RGB')
    return im.resize((1280, 1920), Image.LANCZOS)

def push_frame(base, t, zoom=0.06):
    # 只做横向推镜：纵向保持完整，避免裁掉头发/鞋子
    z = 1.0 + zoom * t
    cw = int(1280 / z)
    x0 = (base.width - cw) // 2
    return base.crop((x0, 0, x0 + cw, base.height)).resize((W, H), Image.LANCZOS)

def vignette(arr, strength=0.35):
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
    m = 1 - strength * np.clip(r, 0, 1) ** 2
    return arr * m[..., None]

def vhs(frame, i, arr_base):
    a = np.array(frame).astype(np.float32)
    # 色差
    dx = 3 if i % 4 < 2 else 2
    a[..., 0] = np.roll(a[..., 0], dx, axis=1)
    a[..., 2] = np.roll(a[..., 2], -dx, axis=1)
    # 扫描线
    a[::3, :, :] *= 0.90
    a[1::3, :, :] *= 0.97
    # 跟踪亮带
    band_y = int((i * 90) % (H + 120)) - 60
    if 0 <= band_y < H:
        a[max(0, band_y):band_y + 26, :, :] += 22
    # 颗粒
    noise = np.random.normal(0, 3.2, (H, W, 1))
    a += noise
    # 轻微降饱和
    g = a.mean(axis=2, keepdims=True)
    a = a * 0.85 + g * 0.15
    im = Image.fromarray(np.clip(vignette(a, 0.42), 0, 255).astype(np.uint8))
    # 录像机 OSD：PLAY ▶ / REC ● / 递增时间码
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f1 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', 40)
    f2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', 36)
    d.text((62, 78), 'PLAY', font=f1, fill=(235, 238, 232, 235))
    d.polygon([(190, 96), (190, 118), (212, 107)], fill=(235, 238, 232, 235))
    d.ellipse([W - 150, 82, W - 128, 104], fill=(220, 40, 40, 230))
    d.text((W - 118, 78), 'REC', font=f1, fill=(235, 238, 232, 220))
    sec = int(i / FPS) + 6
    tc = f'1996 12:{sec:02d}'
    d.text((W - 70, H - 118), tc, font=f2, fill=(240, 240, 232, 240), anchor='rm')
    return np.array(Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB'))

def sand(frame, i, base_rgb):
    arr = np.array(frame).astype(np.float32)
    arr *= 1 + 0.02 * math.sin(i / N * math.pi * 2)
    arr = np.clip(vignette(arr, 0.30), 0, 255).astype(np.uint8)
    im = Image.fromarray(arr)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    rng = np.random.RandomState(7)
    for k in range(70):
        seed = rng.rand(4)
        x = seed[0] * W
        base_y = seed[1] * H
        spd = 40 + seed[2] * 90
        y = (base_y - spd * (i / FPS)) % H
        x += 6 * math.sin((i / FPS) * (0.6 + seed[3]) + k)
        r = 1 + seed[3] * 2.2
        al = int(40 + 120 * (0.4 + 0.6 * abs(math.sin(i / 9 + k))))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 208, 140, al))
    return Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')

def crayon(frame, i, base_rgb):
    arr = np.array(frame).astype(np.float32)
    # 纸纹（低频噪声）
    if i % 24 == 0 or 'grain' not in crayon.__dict__:
        n = np.random.normal(0, 1, (H // 4, W // 4)).astype(np.float32)
        g = np.array(Image.fromarray(((n * 40) + 128).astype(np.uint8)).resize((W, H), Image.BICUBIC), dtype=np.float32) - 128
        crayon.grain = g
    arr += crayon.grain[..., None] * 0.22
    # 手绘抖动（boil）：每 2 帧换一次位移
    if i % 2 == 0:
        crayon.ox, crayon.oy = np.random.randint(-2, 3, 2)
    arr = np.roll(np.roll(arr, crayon.ox, axis=1), crayon.oy, axis=0)
    return np.clip(vignette(arr, 0.22), 0, 255).astype(np.uint8)

def build(name):
    base = load_base(name)
    d = os.path.join(TMP, name)
    os.system(f'rm -rf {d} && mkdir -p {d}')
    for i in range(N):
        t = i / (N - 1)
        f = push_frame(base, t, zoom=0.055 if name != 'vhs' else 0.03)
        if name == 'vhs':
            out = vhs(f, i, base)
        elif name == 'sand':
            out = sand(f, i, base)
        else:
            out = crayon(f, i, base)
        if isinstance(out, Image.Image):
            out = np.array(out)
        Image.fromarray(out).save(os.path.join(d, f'f{i:04d}.png'))
    mp4 = os.path.join(OUT, f'{name}.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-i', f'{d}/f%04d.png',
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '29', '-pix_fmt', 'yuv420p', mp4], check=True)
    Image.open(os.path.join(d, 'f0026.png')).save(os.path.join(OUT, f'{name}_still.jpg'), quality=92)
    print(name, 'ok', os.path.getsize(mp4) // 1024, 'KB')

if __name__ == '__main__':
    for n in (sys.argv[1:] or ['sand', 'vhs', 'crayon']):
        build(n)
