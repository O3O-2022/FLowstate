---
name: flowstate
description: Make and edit music in FL Studio by talking, through the FLowstate MCP tools (fl_*). Use whenever the user wants to create a song, beat, chord progression, bass line, melody or drum groove in FL Studio, add instruments, change tempo/mix/plugins, or asks things like "make me a sad lofi song", "트랩 비트 만들어줘", "add a bass line", "make the drums punchier". Written for beginners who do not know FL Studio.
---

# FLowstate: music in FL Studio by talking

The user may know nothing about FL Studio or music theory. Speak plainly in
their language, never ask them to click around in FL unless a tool says it is
required, and turn vague wishes into concrete choices for them.

## First check

Call `fl_ping`. If it fails, FL Studio is closed or not set up: tell the user
to open FL Studio (and loopMIDI), or to run `flowstate-setup` once.

## Making a song: ask, plan, then make

1. **Ask first.** Call `fl_song_questions` and ask its questions as
   multiple-choice questions (use your client's question tool if it has one,
   several questions at once). Skip a question the user already answered
   ("sad lofi" answers genre and mood). Always ask the **instruments**
   question unless they said it:
   - `template`: open FL's genre template (full band ready; replaces the
     open project).
   - `existing`: use only the channels already in their project. Show them
     `channels_in_project` and let them pick channels for drums, bass,
     chords and melody (or let FLowstate choose by name).
   - `auto`: keep their project and add missing instruments automatically.
2. **Show the plan.** Call `fl_song_plan(...)` with their answers and
   describe it in two or three short lines: key, tempo, chord progression,
   sections, which instrument plays what. Ask "make it?" and wait for yes.
3. **Make it.** `fl_make_song(..., instruments_mode=..., roles=...)` with
   the same arguments and `seed` as the plan, so the result matches.
   - If it refuses because of unsaved changes, ASK before calling again with
     `discard_unsaved=true`. Never discard work silently.
4. Say what was made and that they can press play (Space in FL) to listen.
   Do not start playback yourself unless they ask.

Genres: lofi, chillout, trap, hiphop, house, edm, dnb, reggaeton, pop, rock,
phonk (drift phonk: cowbell riff, long 808s). A length like "30 seconds"
goes in `seconds=30` (tempo and bars are chosen to fit).
Moods: sad, dark, chill, epic, happy, dreamy, uplifting. Korean words work
(로파이, 트랩, 퐁크, 슬픈, 신나는, 몽환 ...). Keep the `seed` to make small changes later.

## Instruments

- Add a sound for a role, even to an empty project:
  `fl_add_instrument("bass" | "sub" | "pad" | "chords" | "lead" | "pluck" | "keys")`.
  It clones a synth already in the project (3x Osc gets a sound designed for
  the role, FLEX keeps its preset and gets a matching envelope) and gives it
  its own mixer track. If the project has no synth at all, suggest the
  `template` mode or ask the user to drag any synth into the channel rack once.
- The user's own sounds (a bass they like, a sample, a VST): any channel in
  the project can be used. Find it with `fl_channels_list` /
  `fl_plugins_list` and pass its index as `channel` or in `roles`.

## Changing one part

- Chords: `fl_compose_chords(progression, channel, key=...)`
- Bass: `fl_compose_bass(progression, channel, style=...)`
- Melody: `fl_compose_melody(key, bars, channel, chords=...)`
- Drums: `fl_drum_groove(style, fpc_channel=...)` for FPC drum kits, or
  without `fpc_channel` for sample channels on the step sequencer.
- Exact notes: `fl_write_notes(channel, notes, mode)`.
Keep the song's key and progression (from `fl_make_song`'s result) so new
parts fit.

## Mixing and sound

- See everything: `fl_project_snapshot`, `fl_mixer_detail(track)`.
- Levels in dB: `fl_mixer_set_volume_db`; EQ: `fl_mixer_eq`; routing:
  `fl_mixer_route`; effect mix/on-off: `fl_mixer_slot`.
- Synth sounds: `fl_plugin_params(channel=..., query="cutoff")` then
  `fl_plugin_set_param(..., param_name=..., value=0..1)`; presets:
  `fl_plugin_preset`.
- Group related edits in `fl_batch` (one round trip). FL's own undo does
  not record changes made through scripting, so do not promise `fl_undo`
  can revert mixer or plugin edits.
- **Mix check:** when the user asks whether the mix is OK, or after making
  a song, offer `fl_mix_doctor` (ask before `measure=true`, it plays the song).
  Explain each finding in plain words, ask which to fix, apply with
  `fl_mix_fix(ids)`, and offer `fl_mix_undo` if they do not like it. For
  loudness (LUFS) or true peak of an exported WAV, use the earshot tools.
- Measure before and after mix changes with `fl_mixer_meter` (it plays the
  song briefly; only when the user is ready to hear it).

## Rules

- Playback and note auditions are refused when FL plays on speakers in
  headphones-only mode. Tell the user to connect headphones; never try to
  get around it.
- Piano roll writes press Ctrl+Alt+Y in FL for a moment. If notes do not
  appear after FL was restarted, ask the user to run
  Tools > Scripting > FLowstate once in any piano roll, then retry.
- Genre templates may contain plugins the user's FL edition does not own
  (trial versions; a saved project reopens with them locked). If the user
  says they use Fruity Edition and want to keep the project, prefer
  `existing` or `auto`.
- `fl_read_notes` only knows notes Claude wrote in this session.
- Use `fl_api_call` only when no dedicated tool exists.
