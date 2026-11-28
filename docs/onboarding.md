# Onboarding Guide

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

This guide walks you through setting up and using the Audio-to-Musical-Road Engineering System.

## Prerequisites

- Python 3.11 or later
- `uv` package manager (`pip install uv`)
- Git

## Installation

```bash
# Clone repository
git clone https://github.com/your-org/musical-road
cd musical-road

# Install dependencies
uv sync --all-extras

# Verify installation
road version
```

Expected output:
```
audio-musical-road 1.0.0
Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.
```

## Environment Health Check

Run the doctor command to verify your environment:

```bash
road doctor --verbose
```

This checks:
- Python version (>= 3.11)
- Required packages (numpy, scipy, librosa, pydantic, matplotlib, svgwrite, typer, ruff, basedpyright)
- Optional packages (pytest, hypothesis, pip-audit)
- Project structure (pyproject.toml, src/, tests/)
- Git repository status

## Your First Melody

### Create a Melody File (CSV)

Create `my_melody.csv`:

```csv
id,start_s,duration_s,pitch_hz,midi_note,confidence,voicing_flag,source
C4,0.0,0.5,261.63,60,1.0,true,manual
D4,0.5,0.5,293.66,62,1.0,true,manual
E4,1.0,0.5,329.63,64,1.0,true,manual
F4,1.5,0.5,349.23,65,1.0,true,manual
G4,2.0,0.5,392.00,67,1.0,true,manual
```

### Validate the Melody

```bash
road melody validate my_melody.csv
```

### Compile to Road Layout

```bash
road compile my_melody.csv \
    --speed-kmh 50 \
    --width-mm 10 \
    --depth-mm 20 \
    --out ./output \
    --project-out ./project
```

This creates:
- `./output/chainage.csv` — Groove chainage data
- `./project/project.json` — Complete project with provenance

### Export Visualization

```bash
road export ./project/project.json --out ./svg
```

Opens `./svg/layout.svg` in your browser.

## Understanding the Output

### chainage.csv Columns
| Column | Description |
|--------|-------------|
| segment_id | Unique segment identifier |
| chainage_start_m | Start chainage (m) |
| chainage_end_m | End chainage (m) |
| frequency_hz | Excitation frequency (Hz) |
| spacing_m | Clear spacing between grooves (m) |
| groove_width_m | Groove width (m) |
| groove_depth_m | Groove depth (m) |
| repetition_distance_m | Distance for one full cycle (m) |

### project.json Structure
```json
{
  "project_hash": "sha256...",
  "source": {"source_path": "...", "source_hash": "..."},
  "melody": {...},
  "confirmation": {...},
  "design_parameters": {...},
  "calibration": {"factor": 1.0, "source": "default"},
  "layout": {...},
  "checker_report": {...},
  "transformation_log": {...},
  "geometry_path": "...",
  "estimator_track": null,
  "safety_notice": "Theoretical proposal..."
}
```

## Running Validation Analyses

### Sensitivity Analysis
```bash
road validation sensitivity ./project/project.json
```

Shows which parameters (speed, width, spacing, depth) most affect frequency.

### Uncertainty Propagation
```bash
road validation uncertainty ./project/project.json \
    --sigma-speed-kmh 1.0 \
    --sigma-width-mm 0.1 \
    --sigma-depth-mm 0.1 \
    --sigma-spacing-mm 0.1
```

Computes frequency uncertainty from input tolerances.

### Benchmark Comparison
```bash
road validation benchmark ./project/project.json
```

Compares predicted frequencies against published field measurements.

### Full Validation Report
```bash
road validation report ./project/project.json --out ./report
```

Generates `validation_report.md` with all analyses.

## Reproducibility

Verify exact reproduction:

```bash
road reproduce ./project/project.json
```

Output: `reproduced exactly: <hash>` or mismatch details.

Use `--report` for JSON output, `--no-strict` to exit 0 on mismatch.

## Common Workflows

### From Audio File
```bash
# Transcribe audio (requires pYIN)
road transcribe audio.wav --out melody.json --confirm

# Then compile
road compile melody.json --speed-kmh 50 --width-mm 10 --depth-mm 20 --out output
```

Note: Transcription output requires explicit human confirmation before use.

### Optimize Infeasible Melody
```bash
road optimize melody.csv \
    --speed-kmh 50 \
    --width-mm 10 \
    --depth-mm 20 \
    --budget-m 100 \
    --out optimized
```

Applies transformations (octave shift, duration compression, note drop) with explanations.

### Export for FEM Analysis
```bash
road validation fem-export ./project/project.json \
    --out ./fem \
    --format abaqus
```

Generates `.inp` files for Abaqus/ANSYS or JSON.

## Safety Reminders

1. **All outputs are theoretical proposals** — never construction specifications
2. **Require professional review** — civil, traffic, acoustics, safety engineering
3. **No public-road authorization** — this software does not approve installations
4. **Transcription needs confirmation** — human must verify before geometry
5. **No CAD export** — SVG only for visualization

## Getting Help

```bash
road --help                    # Top-level help
road compile --help            # Command-specific help
road validation --help         # Subcommand group help
```

## Next Steps

- Read [Physics Derivation](physics-derivation.md) for the math
- See [Constraint Rules](constraint-rules.md) for all checks
- Check [Error Catalog](error-catalog.md) for error meanings
- Review [Project File Schema](project-file-schema.md) for JSON structure