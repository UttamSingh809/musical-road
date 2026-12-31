# Audio-to-Musical-Road

**A deterministic engineering workbench that turns a monophonic melody into a chainage-indexed road-groove layout.**

> **Theoretical proposal — not a construction specification.** Requires professional civil, traffic, acoustics, and safety engineering review.

This project models predicted acoustic excitation, checks declared physical and manufacturability constraints, and exports traceable layout proposals. It is an engineering and research tool, not authorization or guidance for public-road installation.

## Architecture

```mermaid
flowchart LR
    A[Audio / Manual Melody] --> B[pYIN Transcription]
    B --> C[Feasibility Advisor & Transpose]
    C --> D[Human Confirmation Gate]
    D --> E[Deterministic Geometry Compiler]
    E --> F[SVG / CSV / project.json / Proposal DXF]
```

Audio transcription remains an unconfirmed candidate until a person reviews and confirms it. Proposal DXF export has a separate acknowledgment gate.

## Visual highlights

**Feasibility envelope** — predicted repetition distance across pitch and speed, including the 30 mm hard floor.

![Theoretical repetition-distance feasibility envelope](docs/figures/feasibility_envelope.png)

**Packed melody and preserved rests** — compiler-generated G4–A4–B4–C5 layouts at 60 km/h; highlighted rest zones remain ungrooved.

![Theoretical packed and rest-preserved layouts](docs/figures/packed_vs_rests.png)

**Speed-drift sensitivity** — predicted frequency shift and effective tempo ratio for fixed C5 design geometry.

![Theoretical speed-drift sensitivity](docs/figures/speed_drift_sensitivity.png)

All figures show theoretical proposals only; they do not represent field validation.
Regenerate all SVG and PNG figures with `uv run python docs/figures/generate_figures.py`.

## Quickstart

### Core setup

```bash
uv sync --extra web
```

### Local workbench

In one terminal, start the API:

```bash
uv run road serve --port 8000
```

In another terminal, install and start the frontend:

```bash
cd frontend
npm ci
npm run dev
```

Open the local URL printed by Vite. The browser workbench includes audio preview and speed-drift playback controls.

### CLI: transcribe, review, compile, reproduce

Provide your own monophonic audio file. Transcription creates a candidate; review and explicitly confirm it before compilation.

```bash
uv run road transcribe path/to/monophonic.wav --out out/candidate
uv run road melody confirm out/candidate/candidate_melody.json \
  --as "Reviewer Name" \
  --note "Reviewed the detected melody" \
  --out out/confirmed
uv run road compile out/confirmed/confirmed_melody.json \
  --speed-kmh 60 --width-mm 24 --depth-mm 4 \
  --out out/layout --project-out out/project \
  --require-confirmation --preserve-rests
uv run road reproduce examples/reference_project/project.json
uv run road doctor
```

`--preserve-rests` is optional and retains eligible inter-note silence as ungrooved stretches. For a manually authored melody, compile the melody CSV or JSON directly; transcription confirmation applies to transcribed candidates.

## CLI Reference

| Command | Purpose |
|---|---|
| `road version` | Print installed package version |
| `road doctor` | Run environment and health checks |
| `road melody validate` | Validate a melody CSV/JSON file |
| `road transcribe` | Transcribe audio into an unconfirmed candidate melody |
| `road melody confirm` | Confirm a transcribed candidate melody with hash record |
| `road compile` | Compile a melody into theoretical groove layout (`--preserve-rests` optional) |
| `road optimize` | Optimize design parameters against constraints |
| `road export` | Export project artifacts (including proposal-only DXF) |
| `road reproduce` | Verify deterministic reproduction of a `project.json` |
| `road serve` | Launch the local FastAPI workbench backend |
| `road validation sensitivity` | Run parameter sensitivity analysis |
| `road validation uncertainty` | Run uncertainty propagation analysis |
| `road validation benchmark` | Run reference benchmark suite |
| `road validation fem-export` | Export finite-element adapter data |
| `road validation report` | Generate validation summary report |

## Engineering features

- Deterministic geometry compiler using SI quantities and recorded project provenance.
- Human confirmation required before transcribed melodies enter compilation; no confirmation bypass.
- Proposal-only DXF export protected by an explicit acknowledgment gate.
- Optional preservation of rests as ungrooved road stretches.
- Feasibility Advisor with provenance-logged pitch transposition.
- Browser Web Audio preview with speed-drift controls.
- Light Drafting and Dark CAD Blueprint workbench themes.

## Verification

Measured on this checkout during M15 finalization:

| Check | Result |
| --- | --- |
| `uv run ruff check .` | Passed |
| `uv run ruff format --check .` | Passed; 163 files already formatted |
| `uv run basedpyright src` | Passed; 0 errors, 0 warnings, 0 notes |
| `uv run pytest -o addopts='' -q` | 470 passed; 7 warnings |
| `uv run pytest -o addopts='' -m reference -q` | 4 passed; 466 deselected; 1 warning |
| `uv run road reproduce examples/reference_project/project.json` | Reproduced exactly; hash `97002a58eea1` |
| `uv run road doctor` | 17 passed, 1 warning, 0 failed; warning reports the expected uncommitted release changes |
| `npm run typecheck` | Passed |
| `npm run build` | Passed |
| `npm run test:e2e` | 9 passed |

The optional `pip-audit` dependency is present in the existing `dev` extra. Figure totals are computed by the geometry compiler: the sample melody is 33.353352622 m in packed mode and 38.239210169 m with rests preserved.

## Safety boundary

**Theoretical proposal — not a construction specification.** Requires professional civil, traffic, acoustics, and safety engineering review.

Theoretical outputs are not construction specifications and must not be treated as validated for real-world road use. No software output authorizes public-road installation. See [SECURITY.md](SECURITY.md) for the full boundary and export restrictions.

## Project links

- [Architecture](ARCHITECTURE.md)
- [Feature specification](SPEC.md)
- [Security boundary](SECURITY.md)

## License

The project metadata currently identifies the license as `TBD`; no license grant is stated here. Confirm licensing before reuse or redistribution.
