"""Contrôle qualité : planche de 12 images prises à intervalles réguliers dans une vidéo.
    python outils/planche.py docs/videos/mon-sujet/video.mp4 /tmp/planche.png"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

v, out = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 12
d = float(json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", v], capture_output=True, text=True).stdout)["format"]["duration"])
tmp = Path(tempfile.mkdtemp())
ims = []
for i in range(n):
    t = 1.2 + (d - 2.4) * i / (n - 1)
    f = tmp / f"{i}.png"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", v, "-frames:v", "1", "-vf", "scale=360:640", str(f)], check=True)
    ims.append(Image.open(f))
cols = 6
rows = (n + cols - 1) // cols
sheet = Image.new("RGB", (cols * 370 - 10, rows * 650 - 10), "#777")
for i, im in enumerate(ims):
    sheet.paste(im, ((i % cols) * 370, (i // cols) * 650))
sheet.save(out)
print(out, f"{d:.1f} s")
