#!/usr/bin/env python3
"""把序列帧打包成 mp4：python3 scripts/compose.py <帧目录> <输出.mp4> [fps]"""
import subprocess, sys, os

frames, out = sys.argv[1], sys.argv[2]
fps = sys.argv[3] if len(sys.argv) > 3 else "24"
subprocess.run(["ffmpeg", "-y", "-framerate", fps, "-i", os.path.join(frames, "f%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", out], check=True)
print("saved", out)
