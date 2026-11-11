"""Draw docs/assets/src/song.html from a real fl_song_plan result.

Usage: uv run python scripts/make_song_figure.py [genre] [mood] [seed]
"""

import sys
from pathlib import Path

from flowstate import arrange

genre = sys.argv[1] if len(sys.argv) > 1 else "lofi"
mood = sys.argv[2] if len(sys.argv) > 2 else "sad"
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 11
plan = arrange.plan_song(genre, mood, seed=seed)

W, H = 1200, 640
X0, X1 = 150, 1160
LANES = [("drums", "Drums", "#ff8a1f"), ("bass", "Bass", "#7c5cff"),
         ("chords", "Chords", "#2ec4b6"), ("melody", "Melody", "#ff5e8a")]
LANE_Y, LANE_H, GAP = 250, 64, 14
beats = plan.length_beats
sx = lambda b: X0 + (X1 - X0) * b / beats  # noqa: E731
SECTION_COLORS = {"intro": "#2a2f3a", "verse": "#252a35", "chorus": "#2f2a3a",
                  "outro": "#2a2f3a", "pre": "#262b36", "bridge": "#2a2f3a", "drop": "#33293a"}

parts = []
for s in plan.sections:
    x, w = sx(s["start"]), sx(s["start"] + s["bars"] * 4) - sx(s["start"])
    parts.append(f'<rect x="{x:.1f}" y="210" width="{w:.1f}" height="{4 * (LANE_H + GAP) + 30}" '
                 f'fill="{SECTION_COLORS.get(s["name"], "#262a34")}" stroke="#14161c" stroke-width="3"/>')
    parts.append(f'<text x="{x + 10:.1f}" y="232" class="sec">{s["name"].capitalize()}</text>')

for i, (key, label, color) in enumerate(LANES):
    y = LANE_Y + i * (LANE_H + GAP)
    parts.append(f'<text x="40" y="{y + LANE_H / 2 + 6}" class="lane">{label}</text>')
    parts.append(f'<rect x="{X0}" y="{y}" width="{X1 - X0}" height="{LANE_H}" fill="#00000022"/>')
    notes = plan.parts[key]
    if not notes:
        continue
    lo = min(n["pitch"] for n in notes)
    hi = max(n["pitch"] for n in notes)
    span = max(1, hi - lo)
    for n in notes:
        ny = y + 4 + (LANE_H - 10) * (1 - (n["pitch"] - lo) / span)
        nw = max(1.4, sx(n["start"] + n["length"]) - sx(n["start"]) - 0.6)
        op = 0.45 + 0.55 * n["velocity"] / 127
        parts.append(f'<rect x="{sx(n["start"]):.1f}" y="{ny:.1f}" width="{nw:.1f}" height="3.4" '
                     f'rx="1" fill="{color}" opacity="{op:.2f}"/>')

prog = " – ".join(plan.progression)
html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;background:#14161c}}
svg{{display:block;font-family:"Segoe UI","Malgun Gothic",sans-serif}}
.h{{fill:#fff;font-size:30px;font-weight:800}} .sub{{fill:#9aa3b2;font-size:15px}}
.q{{fill:#f2f4f8;font-size:21px;font-weight:600}} .pill{{fill:#d5dae3;font-size:15px;font-weight:600}}
.sec{{fill:#c9cfda;font-size:13px;font-weight:700}} .lane{{fill:#d5dae3;font-size:15px;font-weight:700}}
.foot{{fill:#7d8697;font-size:13px}}
</style></head><body>
<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">
<text x="40" y="58" class="h">One sentence → one song</text>
<rect x="40" y="86" width="430" height="52" rx="26" fill="#2a2d36" stroke="#3a4050"/>
<text x="64" y="119" class="q">💬 "슬픈 로파이 곡 만들어줘"</text>
<text x="490" y="119" class="sub">→  fl_make_song("lofi", mood="sad")</text>
<g>
<rect x="40" y="152" width="150" height="36" rx="18" fill="#1e2129" stroke="#3a4050"/><text x="58" y="176" class="pill">{plan.key}</text>
<rect x="200" y="152" width="110" height="36" rx="18" fill="#1e2129" stroke="#3a4050"/><text x="218" y="176" class="pill">{plan.bpm} BPM</text>
<rect x="320" y="152" width="230" height="36" rx="18" fill="#1e2129" stroke="#3a4050"/><text x="338" y="176" class="pill">{prog}</text>
<rect x="560" y="152" width="200" height="36" rx="18" fill="#1e2129" stroke="#3a4050"/><text x="578" y="176" class="pill">{int(beats // 4)} bars · 4 parts</text>
</g>
{''.join(parts)}
<text x="40" y="{H - 22}" class="foot">Real output of the song builder (seed {seed}): every bar above is a note FLowstate writes into FL Studio's piano roll. The chorus hook repeats.</text>
</svg></body></html>"""
out = Path(__file__).resolve().parents[1] / "docs" / "assets" / "src" / "song.html"
out.write_text(html, encoding="utf-8")
print(out, plan.key, plan.bpm, prog)
