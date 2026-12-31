# Project File Schema

The `ProjectFile` is the single source of truth for a complete compilation. It is emitted as `project.json` and consumed by `road reproduce`.

## Top-Level Fields

```json
{
  "schema_version": "0.1.0",
  "created_utc": "2026-11-27T12:00:00Z",
  "input_hash": "sha256:...",
  "source_audio_path": "examples/melody.wav",
  "melody": { ... },
  "target_speed_m_s": 13.8889,
  "physics_model_version": "0.1.0",
  "calibration_parameters": {
    "calibration_factor": 1.0,
    "provenance": "default"
  },
  "road_length_budget_m": 100.0,
  "constraint_parameters": {
    "min_spacing_m": 0.005,
    "max_spacing_m": 0.5,
    "min_grooves_per_note": 1
  },
  "output_geometry_hash": "sha256:...",
  "warnings": [],
  "software_version": "0.1.0",
  "safety_notice": "Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review, authority approval, and controlled validation."
}
```

## Preserved Rests

The current project schema records the optional `design_parameters.preserve_rests`
flag when it is enabled. A value of `true` means inter-note gaps of at least
20 ms were represented as additional ungrooved transition length. Packed-mode
projects omit the default-false field so existing project hashes and serialized
artifacts remain unchanged; projects created before this option also load as
packed mode.

## Melody Schema

```json
{
  "events": [
    {
      "id": "uuid",
      "source": "manual",
      "pitch_hz": 440.0,
      "midi_note": 69,
      "start_time_s": 0.0,
      "duration_s": 0.5,
      "confidence": 1.0,
      "voicing_flag": true,
      "edited_by_user": false
    }
  ],
  "preprocessing_log": []
}
```

## Geometry Hash

The `output_geometry_hash` is SHA-256 of the canonical `grooves.csv`:
- Rows sorted by `chainage_m` ascending.
- Columns: `chainage_m,groove_width_m,depth_m,note_id,predicted_frequency_hz`
- Floats formatted with 6 decimal places (`%.6f`).
- No header row in the hashed content.

## Reproducibility

`road reproduce project.json`:
1. Reads the input file, hashes it, compares to `input_hash`.
2. Re-runs the full pipeline with recorded parameters.
3. Computes new geometry hash, compares to `output_geometry_hash`.
4. Exits 0 on match, 1 with structured diff on mismatch.

## Example Minimal Project

See `examples/reference_project.json` (committed after Milestone 2).