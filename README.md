<div align="center">

# FLowstate

**Make music in FL Studio by talking to Claude.**
FL Studio를 몰라도, 말로 곡을 만듭니다.

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![FL Studio](https://img.shields.io/badge/FL%20Studio-2026-FF7F00)
![MCP](https://img.shields.io/badge/MCP-server-6E56CF)
![Tests](https://img.shields.io/badge/tests-49%20passing-2EA44F)
![License](https://img.shields.io/badge/license-MIT-blue)

[![Discord](https://img.shields.io/badge/Discord-%EC%B0%B8%EC%97%AC%ED%95%98%EA%B8%B0-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/PTPV93Zd59) [![Ko-fi](https://img.shields.io/badge/Ko--fi-%ED%9B%84%EC%9B%90%ED%95%98%EA%B8%B0-FF5E5B?style=for-the-badge&logo=ko-fi&logoColor=white)](https://ko-fi.com/zip_yogurt)

</div>

<p align="center">
  <img src="docs/assets/demo.gif" width="560" alt="FLowstate building a sad lofi song in FL Studio">
</p>

> "슬픈 로파이 곡 만들어줘"
>
> → FL opens a chillout template with drums, sub bass, pads and piano, sets
> 86 BPM in E minor, and writes a 40-bar song: intro, verse, chorus, verse,
> chorus, outro. (Recorded live; the melody starts at the chorus, bar 13.)

<p align="center">
  <img src="docs/assets/song.png" alt="The song FLowstate wrote: sections and notes per part">
</p>

## What it can do

| | |
|---|---|
| 🎼 **Whole songs from one sentence** | 10 genres × 7 moods, sections, a hook that comes back in every chorus |
| 🎹 **Writes into the piano roll** | voice-led chords, bass lines that follow them, singable melodies, drum grooves |
| 🎛️ **Reads and changes the project** | channels, mixer (volume in dB, EQ in Hz, routing, effect slots), plugin parameters by name, presets, patterns, markers, tempo |
| 📈 **Measures** | per-track peak meter while playing, gain-staging report |
| ↩️ **Safe** | one undo step per batch of edits, crash guards for FL's plugin API, headphones-only mode for public places |
| 🧩 **Everything else** | `fl_api_call` reaches all ~400 FL scripting functions |

51 tools in total. Claude learns how to use them from the bundled skill.

## How it works

<p align="center">
  <img src="docs/assets/architecture.png" alt="Claude to FLowstate server to FL Studio">
</p>

FL Studio's Python sandbox blocks sockets, files, pipes, shared memory and
ctypes, so FLowstate talks to FL through MIDI System Exclusive messages on a
virtual MIDI port (about 12 ms per call). Notes are written by a piano roll
script that FLowstate regenerates for every job.

## Install (Windows, FL Studio 2024+)

1. Install [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html),
   press **+** once to create `loopMIDI Port`, and keep it running.
2. Install [uv](https://docs.astral.sh/uv/).
3. Close FL Studio, then:

```bash
git clone https://github.com/O3O-2022/FLowstate.git
cd FLowstate
uv sync
uv run flowstate-setup --register
```

`flowstate-setup` copies the FL scripts, sets FL's MIDI settings for you,
installs the Claude skill and registers the MCP server in Claude Code and
Claude Desktop. Then open FL Studio and talk to Claude.

**First time after starting FL Studio:** open any piano roll and run
**Tools › Scripting › FLowstate** once. FL forgets the "last script" on
restart, and FLowstate re-runs it with Ctrl+Alt+Y.

## Try saying

- "트랩 비트 만들어줘, 어둡게"
- "make a happy pop song in G major at 110 BPM"
- "add a walking bass line to the chords"
- "the kick is too loud, lower it 3 dB and cut the low end of the pads"
- "find the cutoff on the lead synth and make it darker"

## Limitations (honest)

- FL's scripting API cannot place patterns in the playlist, so a song lives
  in one long pattern (play it in pattern mode).
- Piano roll notes cannot be read back; FLowstate remembers what it wrote.
- Writing notes brings FL to the front for about 0.2 s.
- Windows only for now.

## Development

```bash
uv sync --extra dev
uv run pytest               # 49 tests, no FL Studio needed (fake FL modules)
uv run python scripts/smoke_mcp.py fl_ping   # talk to a running FL over MCP
```

README visuals are reproducible: `scripts/make_song_figure.py` draws the song
figure from a real plan, `scripts/record_demo.py` records only FL's window
while a song is built, `scripts/prepare_demo_frames.py` crops and captions the
frames, FilmCraft turns them into `demo.gif` / `demo.mp4`, and
`scripts/optimize_gif.py` merges duplicate frames.

See [docs/ROADMAP.md](docs/ROADMAP.md) for what is next.

## License

MIT. FL Studio is a trademark of Image-Line; FLowstate is not affiliated with
Image-Line.
