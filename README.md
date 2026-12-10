<div align="center">

<h1><img src="docs/assets/hero.svg" width="100%" alt="FLowstate"></h1>

### Say one sentence. Get a whole song in FL Studio.

Real notes in your piano roll, on real instruments, ready for you to edit.<br>
No music theory and no FL Studio experience needed. Free and open source.

[![Install free](https://img.shields.io/badge/Install_free-FF8A1F?style=for-the-badge)](#install-windows-fl-studio-2024) [![Compare](https://img.shields.io/badge/Compare-343946?style=for-the-badge)](#how-it-compares)

**English** · [한국어](README.ko.md) · [日本語](README.ja.md) · [简体中文](README.zh-CN.md)

[![Tests](https://github.com/O3O-2022/FLowstate/actions/workflows/tests.yml/badge.svg)](https://github.com/O3O-2022/FLowstate/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![FL Studio](https://img.shields.io/badge/FL%20Studio-2024%2B-FF7F00)
![MCP](https://img.shields.io/badge/MCP-server-6E56CF)
![License](https://img.shields.io/badge/license-MIT-blue)

[![Discord](https://img.shields.io/badge/Discord-%EC%B0%B8%EC%97%AC%ED%95%98%EA%B8%B0-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/fQasmAYw9D) [![Ko-fi](https://img.shields.io/badge/Ko--fi-%ED%9B%84%EC%9B%90%ED%95%98%EA%B8%B0-FF5E5B?style=for-the-badge&logo=ko-fi&logoColor=white)](https://ko-fi.com/zip_yogurt)

</div>

<p align="center">
  <img src="docs/assets/demo.gif" width="560" alt="FLowstate building a sad lofi song in FL Studio">
</p>

> "Make me a sad lofi song" (said here in Korean: "슬픈 로파이 곡 만들어줘")
>
> → FL opens a chillout template with drums, sub bass, pads and piano, sets
> 86 BPM in E minor, and writes a 40-bar song: intro, verse, chorus, verse,
> chorus, outro. (Recorded live; the melody starts at the chorus, bar 13.)

<p align="center">
  <img src="docs/assets/song.svg" alt="The song FLowstate wrote: sections and notes per part">
</p>

## Why FLowstate

Most FL Studio MCP servers give your AI a set of controls and leave the music
to it. FLowstate has its own **song builder**.

- **A whole song, not a loop.** Pick a genre and a mood. Drums, bass, chords
  and melody are written for every section, and the hook returns in each chorus.
- **Notes, not an audio file.** Everything lands in the piano roll. Change a
  chord, swap the synth, keep the part you like.
- **You decide first.** Claude asks with simple choices and shows the plan.
  Nothing is written until you say yes.
- **Setup does the fiddly part.** One command creates the MIDI port, fills in
  FL's MIDI settings and registers Claude.
- **Safe in a café.** Turn on headphones-only mode
  (`FLOWSTATE_HEADPHONES_ONLY=1` in the MCP config) and FLowstate refuses to
  play through your speakers.

## How a song is made

<p align="center">
  <img src="docs/assets/chat.en.svg" alt="From request to song">
</p>

1. **You ask:** "Make me a song."
2. **Claude asks back** (multiple choice): genre, mood, tempo, length, and
   which instruments to use:
   - **Genre template:** FL's own template for the genre, full band ready.
   - **My channels only:** the sounds already in your project.
   - **Add automatically:** keep your project and add missing instruments.
3. **Claude shows the plan:** key, tempo, chords, sections, who plays what.
4. **You say yes**, and FLowstate writes every part into FL.

## What it can do

| | |
|---|---|
| 🎼 **Whole songs from one sentence** | 11 genres (incl. phonk) × 7 moods, any length, sections, a hook that comes back in every chorus |
| 💬 **Asks before it makes** | style, mood, tempo, length and which instruments, as multiple-choice questions; shows the plan first |
| 🎹 **Writes into the piano roll** | voice-led chords, bass lines that follow them, singable melodies, drum grooves |
| 🎚️ **Adds instruments** | missing bass, pad or lead? It adds a channel, designs the sound and gives it a mixer track |
| 🎛️ **Reads and changes the project** | channels, mixer (volume in dB, EQ in Hz, routing, effect slots), plugin parameters by name, presets, patterns, markers, tempo |
| 🩺 **Mix Doctor** | finds clipping, no headroom, tracks far too loud or quiet, off-center bass, missing low cuts, EQ boosts fighting each other; fixes only what you approve, and reverts them on request |
| 📈 **Measures** | per-track peak meter while playing, gain-staging report |
| ↩️ **Safe** | revertible mix fixes, crash guards for FL's plugin API, headphones-only mode for public places |
| 🧩 **Everything else** | `fl_api_call` reaches all ~400 FL scripting functions |

56 tools in total. Claude learns how to use them from the bundled skill. You
can speak any language Claude understands.

Each card is the genre's real drum groove, looping at its own tempo:

<p align="center">
  <img src="docs/assets/genres.svg" alt="Drum grooves and tempo ranges of the 11 genres, and the 7 moods">
</p>

## Mix Doctor

Ask "is my mix OK?" It finds the problems, explains them in plain words and
fixes only what you approve. One request puts everything back.

<p align="center">
  <img src="docs/assets/mixdoctor.svg" alt="A sample mix before and after the Mix Doctor's fixes">
</p>

<p align="center"><sub>The real diagnosis run on a sample mix: peaks in dBFS before (left) and expected after the fader changes (right).</sub></p>

## How it compares

| | **FLowstate** | [karl-andres](https://github.com/karl-andres/fl-studio-mcp) | [rosasynthesiz](https://github.com/rosasynthesiz/flstudio-mcp) | [fLMCP](https://github.com/geezoria/FLStudioMCP) | [PostFader](https://github.com/synopsys0/postfader-fl-studio-mcp) |
|---|---|---|---|---|---|
| Whole song from a genre and a mood | ✅ one call, into the piano roll | — | The AI writes the notes, exported as a MIDI file | Separate part generators, or a project file from patterns the AI writes | Multi-step draft plan |
| Installer fills in FL's MIDI settings on Windows | ✅ | By hand | By hand | ✅ | By hand |
| Refuses to play through speakers | ✅ optional | — | — | — | — |
| Guides in Korean, Japanese and Chinese | ✅ | — | — | — | — |
| Mix diagnosis | ✅ | — | ✅ | ✅ | ✅ |
| Loudness (LUFS) | — | — | — | ✅ | ✅ |
| macOS | Not yet | ✅ | ✅ | ✅ most tools | ✅ |
| FL Studio version | 2024+ | 20.7+ | 2025+ | 2024+ | 2026 |

Checked in each project's README and source code on 10 December 2026; "—" means
we did not find it. Something out of date? Please
[open an issue](https://github.com/O3O-2022/FLowstate/issues).

**In short:** to go from an idea to a full song, use FLowstate. If you need
macOS or loudness measurement today, fLMCP and PostFader are good choices.

## Install (Windows, FL Studio 2024+)

1. Install [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html)
   (setup creates FLowstate's own port, `FLowstate In`).
2. Install [uv](https://docs.astral.sh/uv/).
3. Close FL Studio, then:

```bash
git clone https://github.com/O3O-2022/FLowstate.git
cd FLowstate
uv sync
uv run flowstate-setup --register
```

`flowstate-setup` creates the MIDI port, copies the FL scripts, sets
FL's MIDI settings for you,
installs the Claude skill and registers the MCP server in Claude Code and
Claude Desktop. Then open FL Studio and talk to Claude.

**First time after starting FL Studio:** open any piano roll and run
**Tools › Scripting › FLowstate** once. FL forgets the "last script" on
restart, and FLowstate re-runs it with Ctrl+Alt+Y.

## Try saying

- "Make a dark trap beat"
- "Make a happy pop song in G major at 110 BPM, with my own channels"
- "Add a pad and write chords on it"
- "The kick is too loud, lower it 3 dB and cut the low end of the pads"
- "Find the cutoff on the lead synth and make it darker"

## Use your own sounds

FLowstate writes music for **any instrument or sample already in your
project**: your favourite bass synth, a vocal chop in a sampler, a drum kit in
FPC, a third-party VST. Drag the sound into the channel rack once, then say
which channel to use:

- "Write the bass line on my *Reese Bass* channel"
- "Use *Kick*, *Snare* and *Hats* for a boom bap groove"
- "Make a lofi song, but put the chords on *Rhodes*"

Under the hood: `fl_make_song(instruments_mode="existing", roles={"bass": 3, ...})`,
`fl_compose_*(channel=...)`, `fl_drum_groove(channels_map=...)` for one-shot
samples on the step sequencer, `fl_drum_groove(fpc_channel=...)` for drum
plugins, and `fl_add_instrument(role)` for anything that is missing.

## How it works

<p align="center">
  <img src="docs/assets/architecture.svg" alt="Claude to FLowstate server to FL Studio">
</p>

FL Studio's Python sandbox blocks sockets, files, pipes, shared memory and
ctypes, so FLowstate talks to FL through MIDI System Exclusive messages on a
dedicated virtual MIDI port (about 1 ms per call; 1,400+ calls per
second in a stress test without errors). Notes are written by a piano roll
script that FLowstate regenerates for every job. FL's API cannot create
channels, so new instruments are clones of a synth in the project (FL's own
Alt+C) that FLowstate then reshapes.

## FAQ

**Do I need to know FL Studio or music theory?** No. Say what you want in your
own words; Claude asks about the rest.

**Can I edit the result?** Yes. It is ordinary piano roll notes on ordinary
channels.

**Can it use my own plugins and samples?** Yes, any channel in your project.
See [Use your own sounds](#use-your-own-sounds).

**What does it cost?** FLowstate is free under the MIT license. You need FL
Studio and Claude.

**Does it upload my project?** FLowstate runs on your PC and makes no internet
requests of its own. Claude sees what the tools report, such as channel names
and levels.

## Limitations (honest)

- FL's scripting API cannot place patterns in the playlist, so a song lives
  in one long pattern (play it in pattern mode).
- FL's API cannot create channels from scratch. Adding instruments clones a
  synth that is already in the project (3x Osc gets a designed sound, FLEX
  keeps its preset with a role-shaped envelope). A project with no synth at
  all needs the genre template or one synth dragged in.
- Piano roll notes cannot be read back; FLowstate remembers what it wrote.
- Writing notes and adding instruments bring FL to the front for about 0.2 s.
- FL's genre templates can include plugins your FL edition does not own
  (e.g. Harmless or Maximus in Fruity Edition). They play as trial versions,
  and a project saved with them reopens with those plugins locked. Use
  "my channels only" or "add automatically" if that matters to you.
- No audio demo yet; rendering needs a saved project.
- Windows only for now.

## Development

```bash
uv sync --extra dev
uv run pytest               # 65 tests, no FL Studio needed (fake FL modules)
uv run python scripts/smoke_mcp.py fl_ping   # talk to a running FL over MCP
```

README visuals are reproducible: `scripts/make_readme_svgs.py` draws the
SVGs from the real song plan, grooves and tool count, `scripts/record_demo.py` records only FL's window
while a song is built, `scripts/prepare_demo_frames.py` crops and captions the
frames, FilmCraft turns them into `demo.gif` / `demo.mp4`, and
`scripts/optimize_gif.py` merges duplicate frames.

See [docs/ROADMAP.md](docs/ROADMAP.md) for what is next.

## License

MIT. FL Studio is a trademark of Image-Line; FLowstate is not affiliated with
Image-Line.
