# Roadmap

Goal: the FL Studio MCP that reaches the most of FL Studio, so Claude can
raise the quality of a song (arrangement, sound, mix) and keep the project
lean.

What sets it apart is the built-in song builder: a genre and a mood become a
full arrangement in the piano roll. It talks to FL through a two-way JSON
bridge, so it can also *read* the project, measure it, and change almost
anything the FL scripting API exposes.

## P0 — Bridge (done)
- JSON over MIDI SysEx through loopMIDI (FL's sandbox blocks sockets and
  file writes), chunked to fit Windows MIDI buffers, ~12 ms round trip
- Verified live on FL Studio 2026 (26.1.7, API 45); full API surface dumped
  to `docs/fl_api_26.1.7.json` (398 functions)
- Transport, tempo, channels, step sequencer, mixer, patterns, snapshot
- `fl_api_list` / `fl_api_call`: any FL scripting function, whitelisted modules
- Offline test suite with fake FL modules

## P1 — Deep control (done, verified live except the meter)
Lesson learned: FL crashes when plugins.* targets a channel or slot without
a plugin, so every plugin call (including raw `fl_api_call`) checks
`plugins.isValid` first.

- Batch RPC: many operations in one round trip, one undo step
- Undo checkpoints before every change (`general.saveUndo`), `fl_undo`
- Plugins: list every generator and mixer effect, search parameters by
  name, read/set values with readable units, next/previous preset
- Mixer: routing graph (`setRouteTo`), sends, built-in EQ, stereo
  separation, effect slot on/off and mix, track colors
- Playlist and arrangement: track names, colors, mute/solo, markers,
  selection, time signature
- Channel rack: pitch, filter, swing, groups, select/route in bulk

## P2 — Composition
- Piano roll bridge: Claude writes a JSON note batch, a bundled piano roll
  script applies it (notes with velocity, pan, release, fine pitch, slide,
  porta, color), and reads the current notes back
- Music theory engine: keys, scales, chord progressions with voice leading,
  bass lines that follow the chords, drum grooves per genre, humanize
- Generate `.mid` files for anything the live bridge cannot reach

## P3 — Mix doctor
- Live metering: per-track peaks over time, gain staging report
- Render analysis: LUFS, true peak, spectrum balance, stereo width,
  masking between tracks (optional [earshot](https://github.com/Leonxlnx/earshot)
  integration for listening and description)
- Concrete fixes applied through P1 tools, re-measured after each change

## P4 — Project optimization
- Find unused channels, empty mixer tracks, duplicate plugins
- Flag heavy plugins and suggest freezing or rendering to audio
- Edison audio scripts for offline processing

## Transport notes
- FL sends a MIDI script's output to the output port that has the same name
  as the script's input (verified on FL 2026), so a request port and a
  separate reply port on loopMIDI is not possible: replies always come back
  on the request port, and FL hears its own replies (the bridge ignores them).
- Setup creates a dedicated loopMIDI port, `FLowstate In`, and configures it
  (stress test: 29,480 calls in 20 s, no errors).
- Tried: a FLowstate-owned virtual port (teVirtualMIDI) relayed by a small
  process, `flowstate-port`. It works and FL's replies reach only FLowstate,
  but when that process stops while FL has the port open, FL Studio crashes
  in the Windows MIDI driver (wdmaud2.drv; happened twice). It stays an
  experimental opt-in (`flowstate-setup --autostart`); loopMIDI is the
  default. FL did attach to the port when it appeared while FL was running.
- Next: macOS (IAC driver).

## P5 — Release
- Visual README: architecture PNG, demo GIFs, badges, Discord and
  Buy Me a Coffee buttons
- Packaging, one-command install, CI on the fake-FL test suite
