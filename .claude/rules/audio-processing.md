---
description: Audio ingestion and transcription rules
globs: ["src/audio_musical_road/ingest/**", "src/audio_musical_road/transcribe/**", "tests/ingest/**", "tests/transcribe/**"]
---

# Audio Processing Rules

## Ingestion
- Canonical internal format: mono `float32`, 44.1 kHz, normalized to [-1, 1].
- Decode with `soundfile` first; fall back to `librosa.load` for MP3.
- Always detect and record: clipping (any sample |x| >= 1.0), silence
  (RMS below -60 dBFS over >= 0.1 s), duration, original sample rate.
- Never resample inside a transcription function; resample once at ingest.
- Record every preprocessing step in `preprocessing_log` on the melody.

## Transcription
- Use `librosa.pyin` for v1. Preserve per-frame `f0_hz`, `voiced_flag`,
  and `voiced_prob`.
- Never discard unvoiced frames silently — attach them to the melody as
  rest candidates and log the count.
- Note segmentation must enforce a configurable `min_note_duration_s`
  (default 0.08). Notes shorter than this are merged or dropped with a
  logged reason.
- Every transcribed `MusicalEvent` must have `source="transcribed"` and
  a `confidence` in [0, 1] derived from mean voiced probability.
- **Human confirmation gate:** transcribed melodies must pass through
  `road transcribe --review` and be explicitly confirmed before they
  enter the geometry pipeline. There is no bypass flag.

## Testing
- Benchmark against synthetic tones with known F0 (sine, harmonic-rich,
  vibrato). Report octave-error rate, missed-note rate, false-note rate.
- A "harmonic-rich where strongest peak is not F0" fixture is mandatory.
- Never assert exact note boundaries on real recordings; assert ranges.

## Forbidden
- Writing to `data/` from code.
- Auto-confirming transcription.
- Using a single global threshold for voicing decisions; make it a
  documented, configurable parameter.