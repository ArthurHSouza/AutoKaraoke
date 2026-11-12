# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

One More Song turns an MP3 into a karaoke MP4 locally: it removes the vocals, syncs the lyrics word by word, and burns in an ASS subtitle with progressive `\kf` fill, over a customizable background. The UI is a plain HTML/CSS/JS frontend (`frontend/`, ES modules, no build step) served by a FastAPI JSON API (`onemoresong/web/`, started by `server.py`). All user-facing text, code comments, docstrings, error messages and docs are in **Brazilian Portuguese**; keep new ones in Portuguese too.

- `README.md`: user docs (install, usage, options, licences).
- `docs/decisoes.md`: design decisions, rejected alternatives, calibration results. Check it before changing an algorithm, and update it when a decision changes.
- `docs/direitos-autorais.md`: licence and copyright notes for publishing videos.

## Commands

Dependencies are managed with **uv** (`pyproject.toml` + `uv.lock`, Python 3.11; newer Pythons break the ML deps). The project runs on Windows and Linux; on Windows the venv interpreter is `.venv\Scripts\python.exe`, on Linux `.venv/bin/python`.

```bash
uv sync                                    # create/update .venv exactly from uv.lock (torch cu128 index; CPU onnxruntime excluded)
uv run server.py                           # UI at http://127.0.0.1:7860 (ONEMORESONG_PORT, ONEMORESONG_NO_BROWSER=1)
                                           # (double-click launchers: "Abrir One More Song.bat", abrir-one-more-song.sh)
uv run pytest                              # full suite, ~30 s, no AI models loaded
uv run pytest tests/test_subtitles.py      # one file
uv run pytest tests/test_lyrics.py -k clean
uv lock                                    # after editing dependencies in pyproject.toml
```

There is no linter or build step. Some tests call the real `ffmpeg` + libass (`helpers.needs_ffmpeg` skips them if `ffmpeg` isn't on PATH). The gradient background needs a recent FFmpeg (`gradients` with `type`; tested on 7.1 and 9.0).

## Architecture

`pipeline.run(source, opts, anchors, progress)` drives four stages:

1. **Separation** (`audio/separation.py`): BS-RoFormer via `audio-separator` (fp16 autocast) → `vocals.wav` + `instrumental.wav`. Written to a temp dir, then moved into the cache, so a failure never leaves a half-filled cache. In "provided stems" mode (`AudioSource` with `vocals`/`instrumental`, no `mix`), `use_provided_stems` converts the user's tracks instead and rejects pairs whose durations differ by more than 0.5 s.
2. **Lyrics timing** (`lyrics/timed.get_timed_lyrics` → `TimedLyrics`, cached as `timings_<key>.json`):
   - no lyrics: Whisper large-v3 transcription (`lyrics/transcribe.py`, faster-whisper via stable-ts), then the project's own `group_words_into_lines`;
   - pasted lyrics: `lyrics/clean.clean_lyrics` (Genius junk, Cyrillic/Greek homoglyphs), then MMS CTC forced alignment in `lyrics/align.py` using the project's own numpy `ctc_viterbi`. `torchaudio.functional.forced_align` gives wrong paths with the `<star>` token, so don't swap it back;
   - anchors (from assisted sync, validated by `lyrics/marks.marks_from_rows`) split the audio into windows between marked lines; optional line-end marks (`ends`, from holding Enter) close a line's window early;
   - with pasted lyrics, `VoiceActivity` (vocal-stem loudness per 20 ms frame, from `audio/activity.py`) post-processes the CTC result: `_reattach_stray_words` re-aligns lines that a long silence splits into low-confidence pieces (typical of drawn-out vowels), and `_follow_held_notes` extends each line's last word while the voice keeps sounding;
   - `lyrics/quality.assess_quality` sets a UI warning. Its thresholds are calibrated on the test songs (see the comments at the top of `quality.py`).
   - **Bump `lyrics/timed.CACHE_VERSION` whenever the timing algorithm changes.** The key also covers the vocals file identity, the lyrics, the language and the anchors/ends.
3. **Subtitles** (`ass/`, entry point `ass.build_ass`): ASS through pysubs2. Layered modules, bottom-up:
   - `draw.py` (vector drawings `\p3`, `color_tag`), `measure.py` (`escape` of user text; `text_width`/`fit_percent` measured the way libass measures, per font, plus `\fsp`), `styles.py` (style names, layers, `Look`);
   - `layout.py` (two alternating lines, `slot_positions`, `POSITION_CENTER`), `timeline.py` (countdowns; `plan_title`/`audio_offset`: silence to prepend when the opening — brand + title — needs more intro time; `plan_outro`/`audio_padding`: silence to append for the outro, needs `music_duration`);
   - `karaoke.py` (cumulative-rounded `\kf`/`\k`, "jump" mode where each word is its own events, word "pop", dimmed next line, `\p1` box behind the lyrics), `countdown.py` (dots/numbers/pill/bouncing ball, drawn shapes), `pauses.py` (counter in pauses of 10 s or more and in a long intro, "end of lyrics" card), `scenes.py` (brand, watermark, title card, outro);
   - `build.py` puts them together. All optional styling defaults off, so the default output is the original look.
4. **Render** (`render.py`): FFmpeg with one `-filter_complex`: background (`color`, animated `gradients`, looped image with optional `zoompan`, looped video), blur/dim/vignette/grain, an optional visualizer (`showwaves`, or `showcqt` turned into a mirrored bar mask; always built as a horizontal strip, then `vflip`/`transpose` for `visualizer_position` top/left/right), then the `ass` filter, plus the instrumental with `adelay`/`apad`. It walks `ENCODERS` in order (h264_nvenc, then libx264 as a fallback) and parses `-progress` for the progress bar. Tests monkeypatch `ENCODERS` down to libx264 so the output is deterministic.

Shared pieces:
- `paths.py`: every folder. Modules read `paths.X` at call time (never `from .paths import X`), so a test that patches one folder patches it everywhere. `ONEMORESONG_DATA_DIR` moves the data folders (models, cache, output, logs, credenciais) elsewhere; code/assets stay in the repo.
- `timing.py`: the `Word`/`Line` dataclasses, their JSON (de)serialization and `format_time`.
- `config.py`: `KaraokeOptions` (validated; every new field defaults to the original look), colour conversion and `BRAND_YELLOW`.
- `fonts.py`: the 8 bundled subtitle fonts (`assets/fonts`, licences alongside). Family name and bold flag are read from each file; single-weight files must not request bold.
- `media.py` (`probe_duration`), `cache.py` (song cache and disk cleanup), `log.py` (`logs/onemoresong.log` with tracebacks; enabled by `server.py`).
- `scenes.py` details: every video opens with the One More Song brand (`timeline.BRAND_SECONDS` = 2.5 s, always shown) that then becomes a watermark until the outro; its colours (`brand_color`, `brand_accent`) and corner (`brand_corner`) are options; then the title card (`title_style`: cinema, karaoke, maquina, show; `title_adornment`: none, sublinhado, notas, moldura); the outro shows the title card again, the big logo and "Mais uma?", then fades to black. The logo comes from `assets/marca/1moresong-icone.svg` as an ASS drawing. Drawings must use only coordinates >= 0: libass aligns a drawing from (0, 0), so negative points shift it. `build_ass(..., brand=False)` leaves the brand out (tests that draw only the lyrics use it). `pipeline.run` always passes `music_duration`.
- `web/`: `app.create_app` wires the routers and static mounts (`/fonts` → `assets/fonts`, `/marca` → `assets/marca`, `/` → `frontend/`). `uploads.py` keeps this session's uploads in a temp dir; `jobs.Worker` is a single-thread queue (generations, storage clears and YouTube uploads share it; unexpected errors are logged with traceback); `payloads.py` converts JSON ↔ `KaraokeOptions`/`AudioSource` and builds `/api/config` (which also sends `layout`: `position_center`, `brand_seconds`, `stages`, so the browser preview never duplicates those numbers); `routes/generate.py`, `routes/publish.py`, `routes/storage.py`. Option JSON keys are the `KaraokeOptions` field names; background files come as `background_image_id`/`background_video_id`.
- `frontend/`: `index.html`, `css/` (`app.css` design tokens and base components, `video.css` customization and live preview, `flow.css` home/step flow/player/preview animations, `publish.css`), `js/` ES modules: `main.js` (entry, `init`), `util.js`, `state.js` (`S`), `ui.js` (toasts, menus, help, colour picker), `nav.js` (step flow), `source.js`, `panels.js` (Visual step), `preview.js`, `job.js` (generation + player), `publish.js`, `sync.js` (Marcar linhas: Enter marks, holding Enter also marks the line end, Space plays/pauses), `storage.js`, `events.js` (delegated `data-*` handlers). An importer can't reassign another module's `let`; expose a function instead (e.g. `previewFromTitle`). No automated test runs this JS; check changes in a real browser.
- `publish/` (Publicar step, after a generation):
  - `text.py`: title `Música - Banda (Karaoke)`, the fixed bilingual description (PT then EN, copyright notice, hashtags), tags.
  - `thumbnail.py`: 1280×720 JPG in 4 styles (`palco`, `capa`, `neon`, `faixa`) drawn with Pillow; the UI shows the real image. Missing glyphs fall back to Noto Sans Bold with a warning.
  - `state.py`: per-video state next to the MP4 in `output/` (`.publicar.json`, `.thumb.jpg`, `.capa.jpg`); `routes/generate.post_job` creates it after `pipeline.run`; `cache.clear_output` removes it.
  - `youtube.py`: direct upload via the YouTube Data API, **off until the Google project passes the YouTube audit** (unverified projects' uploads are locked private forever). Google libs are imported only inside its functions; tests monkeypatch `youtube._service`/`_media`/`upload`. Credentials and token live in `paths.CRED_DIR` (`credenciais/`, gitignored).

Models are loaded lazily and kept in module globals (`_get_separator`, `transcribe._get_whisper`, `align._get_model`). Tests never load them: they monkeypatch `pipeline.separate`, `pipeline.get_timed_lyrics`, `pipeline.cache_dir_for*`, `lyrics.timed.transcribe_lyrics`/`vocal_activity`, or (web API) `pipeline.run` plus `web.uploads.probe_duration`. `tests/conftest.py` points every `paths` data folder at a temp dir for every test; `tests/helpers.py` has `needs_ffmpeg` and `render_frame` (one real frame through FFmpeg + libass, for pixel checks). Follow the same patterns for new tests.

Runtime dirs (gitignored, under `ONEMORESONG_DATA_DIR` if set): `models/` (about 4.7 GB, downloaded on first run; `models/whisper` is a Hugging Face hub cache, so never move individual `models--X` folders out of it), `cache/`, `output/`, `logs/`, `credenciais/`.

## Environment gotchas

- `import torch` must come before any faster-whisper/ctranslate2 model is created, or you get `libcublas.so.12 is not found` (`lyrics/transcribe.py` imports it first).
- Read audio with `soundfile`. `torchaudio.load` needs torchcodec, which isn't installed.
- `faster-whisper` depends on the CPU `onnxruntime`, which shadows `onnxruntime-gpu`. `pyproject.toml` excludes it via `override-dependencies`; if you ever install with plain pip, uninstall both and `pip install --no-deps onnxruntime-gpu`.
- `torch`, `torchaudio` and `torchvision` must all come from the `pytorch-cu128` index (`[tool.uv.sources]`); a PyPI `torchvision` breaks against CUDA torch.
- The alignment only handles the Latin alphabet (MMS `a–z'`). For non-Latin lyrics, use transcription instead.
- The repo may live in a cloud-synced folder (OneDrive); point `ONEMORESONG_DATA_DIR` outside it to keep gigabytes of models/videos from syncing and files from being locked mid-write.

## Test songs (`samples/`)

- `samples/MusicTest.mp3` (lyrics in `samples/MusicTest.lyrics.txt`, which keeps a Cyrillic "е" on purpose) is a deliberately hard case: the vocals are quiet and muffled, and both Whisper and CTC fail on it. Use it for assisted sync.
- Validate automatic sync on `samples/STARBENDERS - Time Stops ….mp3`.
- `samples/Man You're Wrong - Demob Happy.mp3` is the reference case for drawn-out vowels ("oh yeah" around 49–51 s and 160–165 s, total silence in the vocals from 51 to 70 s).
