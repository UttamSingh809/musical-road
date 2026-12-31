# Audio-to-Musical-Road Engineering System

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

A deterministic Python pipeline that converts monophonic melodies into chainage-indexed road-groove layouts for a declared vehicle speed. Predicts excitation frequencies, checks physical and manufacturability constraints, optimizes infeasible melodies with explainable transformations, and exports SVG, CSV, and provenance-complete JSON project files.

## Quick Start

```bash
# Install
uv sync --all-extras

# Run walkthrough
./scripts/walkthrough.sh

# Or manually:
road version                    # Print version + safety banner
road doctor --verbose           # Environment health check
road melody validate melody.csv # Validate melody file
road compile melody.csv \
    --speed-kmh 50 \
    --width-mm 10 \
    --depth-mm 20 \
    --out output \
    --project-out project       # Compile to layout
# Add --preserve-rests to retain inter-note gaps of at least 20 ms.
road export project/project.json --out svg  # Export SVG
road validation sensitivity project/project.json
road validation uncertainty project/project.json
road validation benchmark project/project.json
road validation report project/project.json --out report
road reproduce project/project.json         # Verify reproducibility
```

## Installation

### Requirements
- Python 3.11+
- `uv` for dependency management

### Install from Source
```bash
git clone https://github.com/your-org/musical-road
cd musical-road
uv sync --all-extras
```

### Docker
```bash
docker build -t audio-musical-road .
docker run --rm audio-musical-road --help
```

## Core Concepts

### Physics Model
The fundamental frequency equation:
```
f = v / (s + w)
```
- `f` = excitation frequency (Hz)
- `v` = vehicle speed (m/s)
- `s` = clear spacing between grooves (m)
- `w` = groove width (m)

A calibration factor `k` (default 1.0) scales predicted frequencies: `f_predicted = k * f`.

### Pipeline Stages
1. **Ingest** — Read melody from CSV/JSON or transcribe from audio
2. **Transcribe** — Optional: extract pitch/time from audio (pYIN)
3. **Melody** — Canonical event representation with confidence, voicing, source
4. **Physics** — Compute groove spacing from frequency, speed, width
5. **Geometry** — Build chainage-indexed layout with transitions
6. **Constraints** — Check hard/soft rules (length, repetition, spacing, frequency)
7. **Optimize** — Apply explainable transformations (octave shift, duration compression, note drop, speed change)
8. **Export** — SVG, chainage.csv, project.json, FEM packets
9. **Validation** — Sensitivity, uncertainty, benchmarks, FEM export, reports

## CLI Commands

| Command | Description |
|---------|-------------|
| `road version` | Print version and safety banner |
| `road doctor` | Environment health checks |
| `road melody validate` | Validate melody file |
| `road compile` | Compile melody to layout; `--preserve-rests` retains inter-note gaps of at least 20 ms |
| `road optimize` | Optimize melody to satisfy constraints |
| `road export` | Export layout.svg from a project.json |
| `road export --format dxf --acknowledgment <path>` | Export DXF proposal-only (see docs/dxf-export.md) |
| `road reproduce` | Verify project reproducibility |
| `road validation sensitivity` | One-at-a-time sensitivity sweeps |
| `road validation uncertainty` | First-order uncertainty propagation |
| `road validation benchmark` | Compare against published benchmarks |
| `road validation fem-export` | Export FEM input packets (Abaqus/ANSYS/JSON) |
| `road validation report` | Generate complete validation report |

## Melody Format

### CSV
```csv
id,start_s,duration_s,pitch_hz,midi_note,confidence,voicing_flag,source
note1,0.0,0.5,440.0,69,1.0,true,manual
note2,0.5,0.5,523.25,72,1.0,true,manual
```

### JSON
```json
{
  "source": "manual",
  "events": [
    {"id": "note1", "start_time_s": 0.0, "duration_s": 0.5, "pitch_hz": 440.0, "midi_note": 69, "confidence": 1.0, "voicing_flag": true},
    {"id": "note2", "start_time_s": 0.5, "duration_s": 0.5, "pitch_hz": 523.25, "midi_note": 72, "confidence": 1.0, "voicing_flag": true}
  ]
}
```

## Output Files

- **chainage.csv** — Chainage-indexed groove positions (start_m, end_m, frequency_hz, ...)
- **layout.svg** — Visual layout with grooves, transitions, warnings
- **project.json** — Complete provenance (melody, parameters, layout, constraints, hashes)
- **transformations.json** — Explainable optimization log
- **validation_report.md** — Sensitivity, uncertainty, benchmarks, FEM packets

## Safety Boundary

**This software emits theoretical proposals only. Never construction specifications.**

Every output includes:
> Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.

- No authorization for public-road installation
- No CAD export (DXF only under four conditions documented in docs/dxf-export.md; DWG and every other CAD format remain forbidden). DXF output must not be used for construction.
- No subprocess calls in export module
- No `--skip-confirmation` flags
- Transcription output requires explicit human confirmation before geometry

## Development

### Commands
```bash
make install       # Install dependencies
make test          # Run tests
make test-fast     # Run tests (exclude slow)
make lint          # Run ruff
make format        # Format with ruff
make typecheck     # Run basedpyright
make ci            # Full CI pipeline
make reproduce     # Verify reference project
make validate      # Full validation + security
make docker-build  # Build Docker image
make security      # Run pip-audit
```

### Testing
```bash
uv run pytest -q              # All tests
uv run pytest -q -m "not slow" # Fast tests only
```

### Type Checking
```bash
uv run basedpyright src
```

## Documentation

- [Onboarding Guide](docs/onboarding.md)
- [Error Catalog](docs/error-catalog.md)
- [Release Checklist](docs/release-checklist.md)
- [Constraint Rules](docs/constraint-rules.md)
- [Physics Derivation](docs/physics-derivation.md)
- [Project File Schema](docs/project-file-schema.md)

## Versioning

This project follows semantic versioning. See [CHANGELOG.md](CHANGELOG.md).

## License

Proprietary — Internal use only.