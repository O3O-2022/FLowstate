"""Crop recorded FL frames to the channel rack + toolbar and add a caption bar.

Usage: uv run --with pillow python scripts/prepare_demo_frames.py <in_dir> <out_dir>
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
dst.mkdir(parents=True, exist_ok=True)
for old in dst.glob("*.png"):
    old.unlink()

CROP = (562, 0, 1330, 720)   # toolbar (tempo, pattern) + channel rack, in 2560x1528 frames
WIDTH = 760
CAPTION = '"슬픈 로파이 곡 만들어줘"  →  FLowstate'
font = ImageFont.truetype(r"C:\Windows\Fonts\malgunbd.ttf", 26)
small = ImageFont.truetype(r"C:\Windows\Fonts\malgun.ttf", 17)

frames = sorted(src.glob("frame_*.png"))
out = []
for f in frames:
    im = Image.open(f).convert("RGB").crop(CROP)
    h = int(im.height * WIDTH / im.width)
    im = im.resize((WIDTH, h), Image.LANCZOS)
    canvas = Image.new("RGB", (WIDTH, h + 64), (20, 22, 28))
    d = ImageDraw.Draw(canvas)
    d.text((22, 13), CAPTION, font=font, fill=(242, 244, 248))
    d.text((WIDTH - 190, 22), "Claude + FL Studio", font=small, fill=(255, 138, 31))
    canvas.paste(im, (0, 64))
    out.append(canvas)

# hold the first frame 1 s and the final result 3 s (at 5 fps)
seq = [out[0]] * 5 + out + [out[-1]] * 15
for i, im in enumerate(seq, 1):
    im.save(dst / f"demo_{i:04d}.png")
print(f"{len(seq)} frames {seq[0].size} -> {dst}")
