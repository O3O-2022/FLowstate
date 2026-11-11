"""Shrink a GIF: merge identical consecutive frames into one longer frame.

Usage: uv run --with pillow python scripts/optimize_gif.py <in.gif> <out.gif>
"""

import sys

from PIL import Image, ImageChops, ImageSequence

src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src)
frames, durations = [], []
for frame in ImageSequence.Iterator(im):
    rgb = frame.convert("RGB")
    d = frame.info.get("duration", 100)
    if frames and ImageChops.difference(rgb, frames[-1]).getbbox() is None:
        durations[-1] += d
        continue
    frames.append(rgb)
    durations.append(d)
durations[-1] = max(durations[-1], 2500)  # rest on the final result
pal = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
       for f in frames]
pal[0].save(dst, save_all=True, append_images=pal[1:], duration=durations, loop=0,
            optimize=True, disposal=1)
print(f"{len(frames)} unique frames, total {sum(durations) / 1000:.1f} s")
