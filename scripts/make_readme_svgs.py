"""Draw the README's animated SVGs from FLowstate's own data.

    hero.svg          the logo in a piano roll, over a real chorus hook
    song.svg          every note of a real song plan
    genres.svg        the drum groove of every genre, looping at its own tempo
    chat.<lang>.svg   from a request to the finished song, per README language
    mixdoctor.svg     what the Mix Doctor finds and changes in a sample mix
    architecture.svg  how Claude reaches FL Studio

Usage: uv run python scripts/make_readme_svgs.py
"""

import re
from html import escape
from pathlib import Path

from flowstate import arrange, mixdoctor, theory

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets"
W = 1000

BG, PANEL, LINE = "#14161c", "#1e2129", "#343946"
TEXT, SOFT, MUTED = "#f2f4f8", "#c9cfda", "#98a1b1"
ORANGE, VIOLET, TEAL, PINK, CLAY = "#ff8a1f", "#8f74ff", "#2ec4b6", "#ff5e8a", "#d97757"

# The README figures all show this song.
PLAN = arrange.plan_song("lofi", "sad", seed=11)


def svg(name: str, height: int, title: str, style: str, body: list[str],
        lang: str = "en") -> None:
    """Write one figure. Without animation every figure is still complete."""
    text = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}" role="img" aria-labelledby="t" xml:lang="{lang}">
<title id="t">{escape(title)}</title>
<style>
text{{font-family:"Segoe UI",system-ui,-apple-system,"Noto Sans",sans-serif;fill:{SOFT};font-size:15px}}
.b{{font-weight:700;fill:{TEXT}}} .m{{fill:{MUTED}}} .s{{font-size:14px}}
{style}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<rect width="{W}" height="{height}" rx="14" fill="{BG}"/>
{chr(10).join(body)}
</svg>
"""
    (OUT / name).write_text(text, encoding="utf-8", newline="\n")
    print(f"{name}: {len(text) / 1024:.0f} KB")


def rect(x, y, w, h, fill, extra="") -> str:
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" {extra}/>'


def label(x, y, text, cls="", extra="") -> str:
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" {extra}>{escape(str(text))}</text>'


# -------------------------------------------------------------------- hero
# The wordmark, drawn as one round pen line per letter: (width, path).
# Cap height 160, lowercase height 100, baseline at y=160.
LETTERS = {
    "F": (82, "M0 160V34Q0 0 34 0H82M0 84H66"),
    "L": (74, "M0 0V126Q0 160 34 160H74"),
    "o": (100, "M50 60A50 50 0 1 1 50 160A50 50 0 1 1 50 60Z"),
    "w": (136, "M0 60V126A34 34 0 0 0 68 126V84M68 126A34 34 0 0 0 136 126V60"),
    "s": (80, "M76 74C68 63 56 60 42 60C18 60 5 70 5 85C5 103 22 106 41 109C62 112 80 117 80 135"
              "C80 151 64 160 41 160C22 160 8 154 0 143"),
    "t": (58, "M20 18V126Q20 160 54 160H58M0 60H56"),
    "a": (100, "M100 110A50 50 0 1 0 100 110.1M100 60V160"),
    "e": (100, "M2 110H100A50 50 0 1 0 86 144"),
}
PEN, SPACING = 25, 46


def wordmark(x: float, y: float, width: float) -> list[tuple[float, str, str]]:
    """The logo's letters as (x, colour, svg path); y is the cap line."""
    word = "FLowstate"
    scale = width / (sum(LETTERS[c][0] + SPACING for c in word) - SPACING + PEN)
    x += PEN / 2 * scale
    out = []
    for i, c in enumerate(word):
        w, d = LETTERS[c]
        color = ORANGE if i < 2 else "#f2f4f8"
        out.append((x, color, f'd="{d}" transform="translate({x:.1f} {y:.1f}) scale({scale:.4f})" fill="none" '
                              f'stroke-width="{PEN}" stroke-linecap="round" stroke-linejoin="round"'))
        x += (w + SPACING) * scale
    return out


def hero() -> None:
    height, keys, rows = 330, 52, 11
    row_h, top = 20, 0
    roll_h = rows * row_h
    x0, x1 = keys, W
    chorus = next(s for s in PLAN.sections if s["name"] == "chorus")
    beats = chorus["bars"] * 4
    loop = beats * 60 / PLAN.bpm  # the playhead runs at the song's tempo
    body = [f'<clipPath id="c"><rect width="{W}" height="{height}" rx="14"/></clipPath><g clip-path="url(#c)">']

    black = {1, 3, 5, 8, 10}  # rows that are black keys, top to bottom (B .. C#)
    for r in range(rows):
        y = top + r * row_h
        if r in black:
            body.append(rect(x0, y, x1 - x0, row_h, "#101217"))
        body.append(rect(0, y, keys, row_h - 1, "#d5dae3"))
        if r in black:
            body.append(rect(0, y + 1, keys * 0.62, row_h - 3, "#23262f", 'rx="2"'))
    for b in range(beats + 1):
        x = x0 + (x1 - x0) * b / beats
        body.append(rect(x, 0, 1, height, "#343946" if b % 4 == 0 else "#20232c"))

    def note(x, y, w, h, color):
        delay = (x - x0) / (x1 - x0) * loop
        body.append(rect(x, y, w, h, color, f'rx="2.5" class="n" style="--c:{color};animation-delay:{delay:.2f}s"'))

    for x, color, path in wordmark(x0 + 70, 50, x1 - x0 - 140):
        delay = (x - x0) / (x1 - x0) * loop
        body.append(f'<path {path} stroke="{color}" class="l" style="--c:{color};animation-delay:{delay:.2f}s"/>')

    # under the name: the chorus hook of the song in the demo
    lane = roll_h
    body.append(rect(0, lane, W, height - lane, "#191c23"))
    body.append(rect(0, lane, W, 1, LINE))
    hook = [n for n in PLAN.parts["melody"] if chorus["start"] <= n["start"] < chorus["start"] + beats]
    lo, hi = min(n["pitch"] for n in hook), max(n["pitch"] for n in hook)
    for n in hook:
        nx = x0 + (n["start"] - chorus["start"]) / beats * (x1 - x0)
        ny = lane + 18 + (height - lane - 44) * (hi - n["pitch"]) / max(1, hi - lo)
        note(nx + 1, ny, n["length"] / beats * (x1 - x0) - 2, 8, PINK)

    body.append(f'<g class="p">{rect(x0 - 1, 0, 2, height, "#ffffff")}</g></g>')
    svg("hero.svg", height, "FLowstate",
        f"""@keyframes hit{{0%,2%{{fill:#fff}}7%,100%{{fill:var(--c)}}}}
@keyframes go{{to{{transform:translateX({x1 - x0}px)}}}}
@keyframes glow{{0%,3%{{stroke:{TEAL}}}9%,100%{{stroke:var(--c)}}}}
.l{{animation:glow {loop:.2f}s linear infinite}} .n{{animation:hit {loop:.2f}s linear infinite}} .p{{opacity:.8;animation:go {loop:.2f}s linear infinite}}""", body)


# -------------------------------------------------------------------- song
def song() -> None:
    height, x0, x1 = 440, 104, W - 24
    beats = PLAN.length_beats
    sx = lambda b: x0 + (x1 - x0) * b / beats  # noqa: E731
    lanes = [("drums", "Drums", ORANGE), ("bass", "Bass", VIOLET),
             ("chords", "Chords", TEAL), ("melody", "Melody", PINK)]
    lane_h, lanes_y = 72, 108
    body = [label(24, 42, f'fl_make_song("{PLAN.genre}", mood="{PLAN.mood}")', "b",
                  'style="font-family:Consolas,ui-monospace,monospace;font-size:17px"'),
            label(x1, 42, f'{PLAN.key}  ·  {PLAN.bpm} BPM  ·  {" – ".join(PLAN.progression)}  ·  '
                          f'{int(beats // 4)} bars', "", 'text-anchor="end"')]
    bottom = lanes_y + lane_h * len(lanes)
    for s in PLAN.sections:
        x, end = sx(s["start"]), sx(s["start"] + s["bars"] * 4)
        body.append(rect(x + 1, 70, end - x - 2, bottom - 70,
                         "#2c2838" if s["name"] in ("chorus", "drop") else PANEL, 'rx="5"'))
        body.append(label(x + 11, 92, s["name"].capitalize(), "s b"))
    for i, (key, name, color) in enumerate(lanes):
        y = lanes_y + i * lane_h
        body.append(label(24, y + lane_h / 2 + 5, name, "b"))
        notes = PLAN.parts[key]
        lo, hi = min(n["pitch"] for n in notes), max(n["pitch"] for n in notes)
        body.append(f'<g fill="{color}">')
        for n in notes:
            ny = y + 10 + (lane_h - 24) * (hi - n["pitch"]) / max(1, hi - lo)
            nw = max(1.3, sx(n["length"]) - sx(0) - 0.6)
            body.append(f'<rect x="{sx(n["start"]):.1f}" y="{ny:.1f}" width="{nw:.1f}" height="4" '
                        f'rx="1" opacity="{0.45 + 0.55 * n["velocity"] / 127:.2f}"/>')
        body.append("</g>")
    body.append(f'<g class="p">{rect(x0, 70, 2, bottom - 70, "#ffffff")}</g>')
    count = sum(len(v) for v in PLAN.parts.values())
    body.append(label(24, height - 14, f"{count} notes, all written by the song builder (seed 11)", "s m"))
    svg("song.svg", height, "The song FLowstate wrote: sections and notes per part",
        f"@keyframes go{{to{{transform:translateX({x1 - x0 - 2}px)}}}}\n"
        ".p{opacity:.75;animation:go 24s linear infinite}", body)


# ------------------------------------------------------------------ genres
NAMES = {"lofi": "Lo-fi", "hiphop": "Hip-hop", "edm": "EDM", "dnb": "Drum & bass"}
DRUM_COLORS = {"kick": ORANGE, "snare": PINK, "clap": PINK}  # the rest is hats and percussion
DRUM_ORDER = ["crash", "perc", "open_hat", "hat", "clap", "snare", "kick"]


def genres() -> None:
    cols, gap, margin = 3, 14, 24
    cw = (W - 2 * margin - (cols - 1) * gap) / cols
    ch, step = 136, (cw - 32) / 16
    cells = list(arrange.GENRES.values())
    moods = [*arrange.MINOR, *arrange.MAJOR]
    rows = -(-(len(cells) + 1) // cols)
    height = 2 * margin + rows * ch + (rows - 1) * gap
    at = lambda i: (margin + i % cols * (cw + gap), margin + i // cols * (ch + gap))  # noqa: E731
    body = []
    for i, g in enumerate(cells):
        x, y = at(i)
        groove = theory.GROOVES[g.drums]
        bar = 240 / (sum(g.bpm) / 2)  # seconds per bar at the genre's usual tempo
        body += [rect(x, y, cw, ch, PANEL, 'rx="10"'),
                 label(x + 16, y + 28, NAMES.get(g.name, g.name.capitalize()), "b", 'style="font-size:17px"'),
                 label(x + cw - 16, y + 28, f"{g.bpm[0]}–{g.bpm[1]} BPM", "s m", 'text-anchor="end"')]
        kit = [d for d in DRUM_ORDER if d in groove]
        assert len(kit) == len(groove), f"DRUM_ORDER misses a drum of {g.drums}"
        pitch = 80 / max(4, len(kit))
        for r, drum in enumerate(kit):
            ry = y + ch - 14 - (len(kit) - r) * pitch
            for s, hit in enumerate(groove[drum]):
                color = "#343a47" if s // 4 % 2 == 0 else "#2a2f3a"
                extra = 'rx="2"'
                if hit != ".":
                    color = DRUM_COLORS.get(drum, TEAL)
                    extra += ' opacity=".5"' if hit == "o" else ""
                body.append(rect(x + 16 + s * step, ry, step - 3, pitch - 4, color, extra))
        body.append(f'<g class="p" style="animation-duration:{bar:.3f}s">'
                    + rect(x + 14.5, y + 40, step, ch - 50, "#ffffff", 'rx="3"') + "</g>")

    x, y = at(len(cells))
    body += [rect(x, y, cw, ch, "none", f'rx="10" stroke="{LINE}" stroke-width="1.5"'),
             label(x + 16, y + 28, f"× {len(moods)} moods", "b", 'style="font-size:17px"')]
    for i, mood in enumerate(moods):
        body.append(label(x + 16 + i % 3 * 96, y + 60 + i // 3 * 26, mood))
    svg("genres.svg", height, f"Drum grooves of the {len(cells)} genres, and the {len(moods)} moods: "
        + ", ".join(moods),
        f"@keyframes go{{to{{transform:translateX({16 * step:.2f}px)}}}}\n"
        ".p{opacity:.22;animation:go 2s steps(16) infinite}", body)


# -------------------------------------------------------------------- chat
CHAT = {
    "en": {"ask": "Make me a song", "yes": "Yes, make it",
           "genre": ("Style?", ["Trap", "Lo-fi", "House", "Phonk"]),
           "mood": ("Mood?", ["Happy", "Sad", "Dreamy", "Dark"]),
           "inst": ("Instruments?", ["Genre template", "My channels", "Add missing"]),
           "plan": "The plan", "done": "{n} notes written into FL Studio",
           "title": "You ask for a song, pick a style, mood and instruments, approve the plan, "
                    "and FLowstate writes it"},
    "ko": {"ask": "곡 하나 만들어줘", "yes": "좋아, 만들어줘",
           "genre": ("스타일은?", ["트랩", "로파이", "하우스", "퐁크"]),
           "mood": ("분위기는?", ["신나는", "슬픈", "몽환", "어두운"]),
           "inst": ("악기는?", ["장르 템플릿", "내 채널만", "자동 추가"]),
           "plan": "이렇게 만들게요", "done": "FL Studio에 노트 {n}개를 썼어요",
           "title": "곡을 부탁하고 스타일, 분위기, 악기를 고른 뒤 계획을 승인하면 FLowstate가 곡을 씁니다"},
    "ja": {"ask": "曲を作って", "yes": "OK、作って",
           "genre": ("スタイルは？", ["トラップ", "ローファイ", "ハウス", "フォンク"]),
           "mood": ("ムードは？", ["楽しい", "切ない", "夢幻的", "ダーク"]),
           "inst": ("楽器は？", ["テンプレート", "自分の音", "自動で追加"]),
           "plan": "こう作ります", "done": "FL Studio に {n} 個のノートを書きました",
           "title": "曲を頼み、スタイル・ムード・楽器を選び、計画を承認すると FLowstate が曲を書きます"},
    "zh-CN": {"ask": "帮我做一首歌", "yes": "好，开始吧",
              "genre": ("什么风格？", ["Trap", "Lo-fi", "House", "Phonk"]),
              "mood": ("什么情绪？", ["欢快", "伤感", "梦幻", "黑暗"]),
              "inst": ("用哪些乐器？", ["风格模板", "我的通道", "自动添加"]),
              "plan": "计划如下", "done": "已在 FL Studio 写入 {n} 个音符",
              "title": "提出需求，选择风格、情绪和乐器，确认计划后 FLowstate 写出整首歌"},
}


def chat(lang: str) -> None:
    c, height = CHAT[lang], 430
    body = []

    def said(right, y, w, text):
        body.extend([rect(right - w, y, w, 44, VIOLET, 'rx="22" fill-opacity=".28"'),
                     label(right - w / 2, y + 28, text, "b", 'text-anchor="middle" style="font-size:17px"')])

    said(476, 24, 220, c["ask"])
    body.append(rect(24, 88, 452, 246, PANEL, 'rx="14"'))
    for i, (key, picked) in enumerate((("genre", 1), ("mood", 1), ("inst", 0))):
        question, options = c[key]
        y = 118 + i * 76
        body.append(label(44, y, question, "b"))
        w = (412 - 8 * (len(options) - 1)) / len(options)
        for j, option in enumerate(options):
            x = 44 + j * (w + 8)
            on = j == picked
            body += [rect(x, y + 12, w, 34, ORANGE if on else BG, f'rx="8" stroke="{ORANGE if on else LINE}"'),
                     label(x + w / 2, y + 34, option, "s", 'text-anchor="middle"'
                           + (' style="fill:#14161c;font-weight:700"' if on else ""))]
    said(476, 358, 220, c["yes"])

    x0, x1 = 504, W - 24
    body += [rect(x0, 24, x1 - x0, 310, PANEL, 'rx="14"'),
             label(x0 + 22, 58, c["plan"], "b", 'style="font-size:20px"'),
             label(x0 + 22, 88, f'{PLAN.key}  ·  {PLAN.bpm} BPM  ·  {int(PLAN.length_beats // 4)} bars'),
             label(x0 + 22, 112, " – ".join(PLAN.progression))]
    left, right = x0 + 88, x1 - 22
    sx = lambda b: left + (right - left) * b / PLAN.length_beats  # noqa: E731
    parts = [("melody", "Melody", PINK), ("chords", "Chords", TEAL),
             ("bass", "Bass", VIOLET), ("drums", "Drums", ORANGE)]
    for i, (key, name, color) in enumerate(parts):
        y = 172 + i * 38
        body.append(label(x0 + 22, y + 19, name, "s"))
        for s in PLAN.sections:
            a, b = sx(s["start"]), sx(s["start"] + s["bars"] * 4)
            on = key in s["parts"]
            body.append(rect(a + 1.5, y, b - a - 3, 28, color if on else BG,
                             f'rx="5" opacity="{0.55 + 0.45 * (s["name"] == "chorus") if on else 1}"'))
    for s in PLAN.sections:
        body.append(label(sx(s["start"]) + 2, 160, s["name"].capitalize(), "m", 'style="font-size:13px"'))
    count = sum(len(v) for v in PLAN.parts.values())
    body += [rect(x0, 358, x1 - x0, 44, TEAL, 'rx="12" fill-opacity=".2"'),
             f'<path d="M{x0 + 22} 380l6 6 11-12" fill="none" stroke="{TEAL}" stroke-width="3"/>',
             label(x0 + 52, 386, c["done"].format(n=count), "b")]
    svg(f"chat.{lang}.svg", height, c["title"], "", body, lang)


# -------------------------------------------------------------- mix doctor
def mix_doctor() -> None:
    """Run the real diagnosis on a sample mix and draw what its fixes change."""
    def track(index, name, pan=0.0, effects=()):
        return {"index": index, "name": name, "volume_db": 0.0, "pan": pan, "stereo_sep": 0.0,
                "solo": False, "eq": [{"band": 0, "gain_db": 0.0, "freq_hz": 90.0}],
                "effects": [{"slot": 0, "name": e} for e in effects]}

    tracks = [track(0, "Master", effects=["Fruity Limiter"]), track(1, "Kick"), track(2, "Sub", pan=0.4),
              track(3, "Pad"), track(4, "Lead"), track(5, "Hats")]
    channels = [{"name": t["name"], "mixer_track": t["index"]} for t in tracks[1:]]
    peaks = {0: 0.4, 1: -6.0, 2: -7.0, 3: -10.0, 4: -9.0, 5: -40.0}
    changes: dict[int, list[str]] = {t["index"]: [] for t in tracks}
    after = dict(peaks)
    for finding in mixdoctor.diagnose(tracks, channels, peaks):
        for op in finding.ops:
            p = op["params"]
            if "db" in p:
                after[p["index"]] += p["db"]
                text = f'{p["db"]:+.1f} dB'.replace("-", "−")
            elif "pan" in p:
                text = "pan → center"
            elif "freq_hz" in p:
                text = f'low cut {p["freq_hz"]} Hz'
            else:
                raise ValueError(f"no drawing for {op}")
            changes[p["index"]].append(text)

    height, top, meter = 350, 72, 180
    gap = 14
    w = (W - 48 - gap * 5) / 6
    level = lambda db: meter * (min(db, 6) + 54) / 60  # noqa: E731  -54..+6 dB
    body = []
    for i, t in enumerate(tracks[1:] + tracks[:1]):
        n, x = t["index"], 24 + i * (w + gap)
        hot = peaks[n] >= 0
        bottom = top + meter
        body += [rect(x, 24, w, height - 48, PANEL, f'rx="10" stroke="{PINK if hot else PANEL}"'),
                 label(x + 16, 54, t["name"], "b", 'style="font-size:17px"')]
        for k, (db, color) in enumerate(((peaks[n], PINK if hot else "#5a6274"), (after[n], TEAL))):
            mx = x + 16 + k * 62
            h = level(db)
            body += [rect(mx, top, 14, meter, BG, 'rx="3"'), rect(mx, bottom - h, 14, h, color, 'rx="3"'),
                     label(mx + 18, max(top + 12, bottom - h + 5), f"{db:+.1f}".replace("-", "−"), "m",
                           'style="font-size:13px"')]
        for k, text in enumerate(changes[n] or ["OK"]):
            body.append(label(x + 16, bottom + 28 + k * 22, text, "s b" if changes[n] else "s m"))
    svg("mixdoctor.svg", height, "Peak levels of a sample mix before and after the Mix Doctor's fixes, "
        "with each change it makes", "", body)


# ------------------------------------------------------------ architecture
def architecture() -> None:
    server = (ROOT / "src" / "flowstate" / "server.py").read_text(encoding="utf-8")
    tools = len(re.findall(r"^@mcp\.tool", server, re.M))
    height, top, box_h = 420, 24, 372
    body = []

    def box(x, w, color, title, sub):
        body.extend([rect(x, top, w, box_h, PANEL, f'rx="12" stroke="{LINE}" stroke-width="1.5"'),
                     f'<circle cx="{x + 25}" cy="{top + 31}" r="6" fill="{color}"/>',
                     label(x + 40, top + 38, title, "b", 'style="font-size:20px"'),
                     label(x + 20, top + 64, sub, "s m")])

    def items(x, w, y, gap, rows):
        for i, (name, sub) in enumerate(rows):
            body.extend([rect(x + 20, y + i * gap, w - 40, 1, LINE),
                         label(x + 20, y + i * gap + 21, name, "b"),
                         label(x + 20, y + i * gap + 39, sub, "s m")])

    def wire(x1, x2, y, color, name, sub, both=False):
        head = f'<path d="M{x2 - 9} {y - 6}L{x2} {y}L{x2 - 9} {y + 6}z" fill="{color}"/>'
        if both:
            head += f'<path d="M{x1 + 9} {y - 6}L{x1} {y}L{x1 + 9} {y + 6}z" fill="{color}"/>'
        a = x1 + 9 if both else x1
        body.extend([f'<path d="M{a} {y}H{x2 - 9}" stroke="{color}" stroke-width="2" opacity=".4"/>',
                     f'<path d="M{a} {y}H{x2 - 9}" stroke="{color}" stroke-width="3" class="w"/>', head,
                     label((x1 + x2) / 2, y - 14, name, "b s", 'text-anchor="middle"')])
        if sub:
            body.append(label((x1 + x2) / 2, y + 25, sub, "s m", 'text-anchor="middle"'))

    box(24, 190, CLAY, "Claude", "Code or Desktop")
    items(24, 190, 110, 94, [("You talk", "in any language"), ("FLowstate skill", "knows the workflow"),
                             (f"{tools} tools", "fl_make_song, …")])
    box(298, 270, VIOLET, "FLowstate", "MCP server in Python")
    items(298, 270, 110, 47, [
        ("Song builder", "genre × mood → arrangement"), ("Theory engine", "keys, chords, voice leading"),
        ("Piano roll writer", "a new script for every job"), ("Mix Doctor", "finds, fixes and reverts"),
        ("Headphones guard", "no sound on speakers"), ("Crash guard", "safe plugin calls")])
    box(718, 258, ORANGE, "FL Studio", "2024 and newer")
    items(718, 258, 110, 188, [("MIDI script", "channels, steps, patterns"),
                               ("Piano roll script", "notes, slides, markers")])
    body += [label(738, 169, "mixer, EQ, routing, plugins", "s m"),
             label(738, 189, "tempo, transport, undo", "s m"),
             label(738, 209, "~400 API functions", "s m")]

    wire(218, 294, 196, CLAY, "MCP", "", both=True)
    wire(574, 712, 160, VIOLET, "SysEx over MIDI", "~1 ms per call", both=True)
    wire(574, 712, 320, ORANGE, "Generated script", "run by Ctrl+Alt+Y")
    svg("architecture.svg", height, "Claude talks to the FLowstate server over MCP; the server reaches "
        "FL Studio through MIDI SysEx and a generated piano roll script",
        "@keyframes go{to{stroke-dashoffset:-48}}\n"
        ".w{stroke-dasharray:10 38;animation:go 1.4s linear infinite}", body)


if __name__ == "__main__":
    hero()
    song()
    genres()
    for language in CHAT:
        chat(language)
    mix_doctor()
    architecture()
