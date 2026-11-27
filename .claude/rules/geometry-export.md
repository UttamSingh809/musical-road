---
description: Geometry layout and export rules
globs: ["src/audio_musical_road/geometry/**", "src/audio_musical_road/export/**", "tests/geometry/**", "tests/export/**"]
---

# Geometry & Export Rules

## Layout
- Chainage is monotonically increasing from 0.0 m. No negative chainage.
- Each note occupies `length_m = speed_m_s * duration_s` and contains
  `floor(length_m / repetition_distance_m)` complete grooves.
- A note with zero complete grooves is a hard error
  (`NoteTooShortError`); suggest lengthening the note or raising speed.
- Transition zones between notes contain no grooves and have a length of
  at least one repetition distance of the longer-spacing neighbour.
  Log the transition length per boundary.

## Export
- Three synchronized artifacts per successful compile:
  1. `layout.svg` — visual, annotated, with the safety banner in a header block.
  2. `grooves.csv` — `chainage_m,groove_width_m,depth_m,note_id,predicted_frequency_hz`.
  3. `project.json` — full `ProjectFile` schema (see docs/project-file-schema.md).
- **The safety banner is mandatory in the SVG and in the JSON top-level
  `safety_notice` field.** Never omit it, even in tests, except in
  explicit negative tests that assert its presence.
- Rounding: round only at export. CSV to 1e-4 m; SVG coordinates to 0.1 mm.
  Document precision in the export function docstring.
- Never emit DXF or any CAD-native format in v1. That is a v2 adapter
  behind human review.

## Determinism
- The layout compiler must be pure. No global state, no time, no random.
- The output hash is SHA-256 of the canonical CSV (sorted rows, fixed
  formatting). `road reproduce` compares this hash.