# ARCHITECTURE.md — System Design

## 1. Purpose
Define service boundaries, data flow, schemas, and invariants so that
human and AI contributors respect the same structural patterns.

## 2. Pipeline
```
Input Layer → Musical Event Layer → Physics/Geometry Engine →
Constraints & Feasibility → Output Layer
```
Every arrow carries a typed, serializable payload. Every transformation
is logged with input hash, parameter set, model version, output hash.

## 3. Modules

| Module | Responsibility | Imports allowed |
|---|---|---|
| `ingest` | Decode, resample, downmix, detect clipping/silence. | stdlib, soundfile, librosa, numpy |
| `transcribe` | pYIN F0, voicing, note segmentation. | librosa, numpy, ingest |
| `melody` | Schemas and manual ingestion. | pydantic, stdlib |
| `physics` | `f = v/(s+w)`, duration→length, calibration. | numpy only |
| `geometry` | Chainage placement, groove list, transitions. | physics, numpy |
| `constraints` | Hard/soft rules, optimizer. | physics, geometry, scipy.optimize |
| `export` | SVG, CSV, JSON project. | geometry, constraints, project |
| `project` | Provenance, hashing, reproduce. | all of the above |
| `cli` | Typer entry points. | all of the above |

Dependency direction is strictly left-to-right above. A module may not
import from a module to its right. `cli` is the only exception.

## 4. Core schemas

### MusicalEvent
```
id: str (uuid)
source: Literal["manual","transcribed","imported"]
pitch_hz: float > 0
midi_note: int | None
start_time_s: float >= 0
duration_s: float > 0
confidence: float in [0,1]
voicing_flag: bool
edited_by_user: bool
```

### GrooveSpecification
```
target_frequency_hz, target_speed_m_s, groove_width_m,
clear_spacing_m, repetition_distance_m, depth_m
```

### RoadSegment
```
start_chainage_m, end_chainage_m, events, grooves, constraints_checked
```

### ProjectFile
```
schema_version, created_utc, input_hash, source_audio_path,
melody, target_speed_m_s, physics_model_version,
calibration_parameters, road_length_budget_m,
output_geometry_hash, warnings, software_version, safety_notice
```

Full JSON examples in `docs/project-file-schema.md`.

## 5. Invariants
- Internal units are SI only.
- The physics engine is pure and deterministic.
- Transcription never bypasses the human-review gate.
- Every exported artifact contains the safety notice.
- No module writes outside its designated output directory.

## 6. Error taxonomy
All exceptions live in `src/audio_musical_road/errors.py`:
`InfeasibleFrequencyError`, `NoteTooShortError`, `BudgetExceededError`,
`ConstraintViolationError`, `TranscriptionConfidenceError`,
`UnitMismatchError`, `ReproducibilityError`.

## 7. Persistence
- No database in v1.
- Project files are JSON on disk; inputs are file paths + hashes.
- `data/` is gitignored and never written by code.

## 8. Extension points (v2+)
- Polyphony via multi-lane assignment.
- DXF export behind human review.
- FastAPI surface wrapping the CLI.
- External FEM simulator adapter for validation.