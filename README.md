# Audio-to-Musical-Road Engineering System

A deterministic software pipeline that converts a monophonic melody —
manually entered or transcribed from audio — into a chainage-indexed
road-groove layout for a declared vehicle speed, checks physical and
manufacturability constraints, optimizes infeasible melodies with
explainable transformations, and exports SVG, CSV, and a
provenance-complete JSON project file.

> **Theoretical proposal — not a construction specification.**
> Real-road implementation requires qualified civil, traffic, acoustics,
> and safety engineering review, authority approval, and controlled
> validation. This software does not certify safety and does not
> authorize public-road installation.

## Quick start
```bash
uv sync
uv run pytest -q
uv run road --help
uv run road compile examples/reference_melody.csv \
    --speed-kmh 50 --width-mm 24 --depth-mm 4 \
    --out out/
```

## What it does
1. Accepts a melody (CSV/JSON) or audio file.
2. Transcribes audio with pYIN, then requires human confirmation.
3. Converts each note to a groove repetition distance via `f = v/(s+w)`.
4. Places grooves along chainage with explicit transition zones.
5. Checks hard and soft constraints; optimizes infeasible melodies with a
   logged transformation list.
6. **Validates** the layout: sensitivity sweeps, uncertainty propagation,
   benchmark comparison, FEM export packets, and Markdown reports.
7. Exports `layout.svg`, `grooves.csv`, and `project.json`.

## What it does not do (v1)
- Polyphonic transcription.
- Construction drawings or certification.
- Real-time processing.
- Public-road deployment.
- **Validation of the physical model** — all analyses are first-order,
  uncalibrated, and require professional engineering review.

## Repository map
- `AGENTS.md` — agent contract (read first if you are an AI agent).
- `ARCHITECTURE.md` — system design and data flow.
- `SPEC.md` — feature acceptance criteria.
- `SECURITY.md` — safety and security boundaries.
- `TASKS.md` — current milestones.
- `docs/` — physics derivation, constraint rules, schema.

## Development
```bash
uv run ruff check .
uv run ruff format --check .
uv run basedpyright src
uv run pytest -q
```

## License
TBD — do not redistribute until chosen.