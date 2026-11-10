# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

AutoKaraoke turns an MP3 into a karaoke MP4 locally: it removes the vocals, syncs the lyrics word by word, and burns in an ASS subtitle with progressive `\kf` fill. The UI is Gradio (`app.py`). All user-facing text, code comments, docstrings, error messages and docs are in **Brazilian Portuguese**; keep new ones in Portuguese too.

- `README.md`: user docs (install, usage, options, licences).
- `PlanoTecnico.md`: design decisions, rejected alternatives, calibration results. Check it before changing an algorithm, and update it when a decision changes.

## Commands

Always use the project venv (Python 3.11; newer Pythons break the ML deps):

```bash
.venv/bin/python app.py                                   # UI at http://127.0.0.1:7860 (GRADIO_SERVER_PORT to change)
.venv/bin/python -m pytest                                # full suite, ~8 s, no AI models loaded
.venv/bin/python -m pytest tests/test_subtitles.py        # one file
.venv/bin/python -m pytest tests/test_lyrics.py -k clean  # one test / pattern
```

There is no linter or build step. Some tests call the real `ffmpeg` + libass (skipped if `ffmpeg` isn't on PATH).

## Architecture

`pipeline.run(source, opts, anchors, progress)` drives four stages, each a module:

1. **Separation** (`separation.py`): BS-RoFormer via `audio-separator` (fp16 autocast) → `vocals.wav` + `instrumental.wav`. Written to a temp dir, then moved into the cache, so a failure never leaves a half-filled cache. In "provided stems" mode (`AudioSource` with `vocals`/`instrumental`, no `mix`), `use_provided_stems` converts the user's tracks instead and rejects pairs whose durations differ by more than 0.5 s.
2. **Lyrics timing** (`lyrics.get_timed_lyrics` → `TimedLyrics`):
   - no lyrics: Whisper large-v3 transcription (faster-whisper via stable-ts), then the project's own `group_words_into_lines`;
   - pasted lyrics: `clean_lyrics` (Genius junk, Cyrillic/Greek homoglyphs), then MMS CTC forced alignment in `alignment.py` using the project's own numpy `ctc_viterbi`. `torchaudio.functional.forced_align` gives wrong paths with the `<star>` token, so don't swap it back;
   - anchors (from assisted sync) split the audio into windows between marked lines; optional line-end marks (`ends`, from holding Enter) close a line's window early;
   - with pasted lyrics, `VoiceActivity` (vocal-stem loudness per 20 ms frame) post-processes the CTC result: `_reattach_stray_words` re-aligns lines that a long silence splits into low-confidence pieces (typical of drawn-out vowels), and `_follow_held_notes` extends each line's last word while the voice keeps sounding;
   - `assess_quality` sets a UI warning. Its thresholds are calibrated on the two test songs (see the comments at the top of `lyrics.py`).
3. **Subtitles** (`subtitles.py`): ASS through pysubs2. Two alternating lines, cumulative-rounded `\kf`, a "• • •" countdown, an optional title screen, and width-fitting via Pillow measured the way libass measures. `audio_offset()` returns the silence to prepend when the title needs more intro time. The renderer delays the audio by that amount, and the subtitle times are shifted to match.
4. **Render** (`render.py`): FFmpeg with a lavfi color background, the `ass` filter and the instrumental. It walks `ENCODERS` in order (h264_nvenc, then libx264 as a fallback) and parses `-progress` for the progress bar. Tests monkeypatch `ENCODERS` down to libx264 so the output is deterministic.

Shared pieces:
- `timing.py`: the `Word`/`Line` dataclasses and their JSON (de)serialization, used by every stage.
- `config.py`: `KaraokeOptions` and colour conversion (hex → ASS `&HAABBGGRR`, hex → FFmpeg).
- `cache.py`:
  - `cache/<sha256>/` holds one folder per song. For provided stems, the folder name is the SHA-256 of both file hashes. The cleanup only touches 64-hex folder names.
  - Lyrics timings are cached as `timings_<key>.json`. The key covers `CACHE_VERSION`, the vocals file identity, the lyrics, the language and the anchors. **Bump `lyrics.CACHE_VERSION` whenever the timing algorithm changes.**
- `sync_ui.py`: the "Sincronização assistida" tab. A JS tap-to-mark player (`JS_ON_LOAD`: Enter marks, holding Enter also marks the line end, Space only plays or pauses) sends `{marks, ends}` to an editable Dataframe, which `marks_from_rows` turns into `(anchors, ends)`. No test runs this JS, so check changes to it in a real browser.
- `app.py`: wires the Gradio Blocks tabs (Gerar / Sincronização assistida / Armazenamento). It runs with `queue(default_concurrency_limit=1)` because there is a single GPU, and only serves files from `output/` and `cache/`.

Models are loaded lazily and kept in module globals (`_get_separator`, `_get_whisper`, `alignment._get_model`). Tests never load them: they monkeypatch `pipeline.separate`, `pipeline.get_timed_lyrics`, `pipeline.cache_dir_for*` or `app.pipeline.run`. Follow the same pattern for new tests.

Runtime dirs (gitignored): `models/` (about 4.7 GB, downloaded on first run; `models/whisper` is a Hugging Face hub cache, so never move individual `models--X` folders out of it), `cache/` and `output/`.

## Environment gotchas

- `import torch` must come before any faster-whisper/ctranslate2 model is created, or you get `libcublas.so.12 is not found`.
- Read audio with `soundfile`. `torchaudio.load` needs torchcodec, which isn't installed.
- Installing or upgrading `faster-whisper` brings back the CPU `onnxruntime`, which shadows `onnxruntime-gpu`. Fix: uninstall both, then `pip install --no-deps onnxruntime-gpu`.
- The alignment only handles the Latin alphabet (MMS `a–z'`). For non-Latin lyrics, use transcription instead.

## Test songs

- `assets/MusicTest.mp3` (lyrics in `assets/MusicTest.lyrics.txt`, which keeps a Cyrillic "е" on purpose) is a deliberately hard case: the vocals are quiet and muffled, and both Whisper and CTC fail on it. Use it for assisted sync.
- Validate automatic sync on `assets/STARBENDERS - Time Stops ….mp3`.
- `assets/Man You're Wrong - Demob Happy.mp3` is the reference case for drawn-out vowels ("oh yeah" around 49–51 s and 160–165 s, total silence in the vocals from 51 to 70 s).
