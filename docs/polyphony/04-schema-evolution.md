# Schema Evolution: v1.0 → v2.0 for Polyphonic Support

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

This document describes the schema migration strategy for the chosen Approach B (Perceptual Reduction) in Milestone 9, and the future path to Approach C (Multi-Lane) in v2.0.

---

## 1. Milestone 9: v1.1 Schema (Backward Compatible)

### 1.1 Design Principle
**Zero breaking changes.** All v1.0 `project.json` files must load and reproduce identically in v1.1. New fields are optional with sensible defaults.

### 1.2 MusicalEvent Changes (src/audio_musical_road/melody/schemas.py)

```python
class MusicalEvent(BaseModel):
    # ... existing fields unchanged ...

    # NEW in v1.1: Optional chord metadata for polyphonic provenance
    original_chord: list[float] | None = Field(
        default=None,
        description="Original chord pitches in Hz (for polyphonic source reduction). "
        "If present, this event represents a perceptual reduction of these pitches. "
        "The pitch_hz field is the reduced (root) pitch used for groove generation.",
    )
    reduction_strategy: Literal["root", "bass", "spectral_centroid"] | None = Field(
        default=None,
        description="Strategy used to reduce chord to single pitch. "
        "'root' = lowest pitch (default for tonal music), "
        "'bass' = explicitly marked bass note, "
        "'spectral_centroid' = energy-weighted mean frequency.",
    )
```

**Validation rules**:
- If `original_chord` is present: `len(original_chord) >= 2`, all values > 0
- `pitch_hz` must be one of the values in `original_chord` (typically the lowest)
- `reduction_strategy` required if `original_chord` present

### 1.3 Melody Changes

```python
class Melody(BaseModel):
    # ... existing fields unchanged ...

    # NEW in v1.1: Optional polyphonic source metadata
    polyphonic_source: bool = Field(
        default=False, description="True if this melody was reduced from a polyphonic source."
    )
    reduction_method: str | None = Field(
        default=None,
        description="Description of reduction method (e.g., 'manual_root_selection', 'auto_bass_extraction').",
    )
```

### 1.4 ProjectFile Changes (src/audio_musical_road/project/schema.py)

```python
class DesignParametersRecord(BaseModel):
    # ... existing fields unchanged ...

    # NEW in v1.1: Polyphonic reduction parameters
    polyphonic_reduction: bool = Field(
        default=False, description="Whether perceptual reduction was applied."
    )
    reduction_strategy: str | None = Field(
        default=None, description="Global reduction strategy if uniform across melody."
    )
```

```python
class ProjectFile(BaseModel):
    # ... existing fields unchanged ...

    # NEW in v1.1: Polyphonic provenance
    polyphonic_provenance: dict[str, Any] | None = Field(
        default=None,
        description="Complete polyphonic reduction provenance: "
        "source_type, source_hash, reduction_algorithm, "
        "per-event reduction decisions.",
    )
```

### 1.5 Geometry Export (grooves.csv)

**No column changes** — grooves.csv remains per-groove physics output.
- Add optional metadata file: `chord_metadata.csv` with columns:
  `segment_id, event_id, original_chord_hz, reduction_strategy`

### 1.6 SVG Export

- No visual changes to groove rendering
- Add optional tooltip/legend entry: "♫ = reduced chord (click for details)"
- JavaScript hover could show original chord (progressive enhancement)

### 1.7 Reproducibility

- `input_hash` includes `original_chord` and `reduction_strategy` in melody events
- `geometry_hash` unchanged (grooves.csv identical for same reduced melody)
- `road reproduce` works identically — v1.0 projects reproduce; v1.1 projects reproduce

---

## 2. Migration Procedures

### 2.1 Upgrading v1.0 → v1.1 Project Files

```python
def migrate_v1_to_v11(project_dict: dict) -> dict:
    """Add v1.1 fields with defaults."""
    project_dict.setdefault("polyphonic_reduction", False)
    project_dict.setdefault("reduction_strategy", None)
    project_dict.setdefault("polyphonic_provenance", None)
    
    # Migrate melody events
    if "melody" in project_dict and "events" in project_dict["melody"]:
        for event in project_dict["melody"]["events"]:
            event.setdefault("original_chord", None)
            event.setdefault("reduction_strategy", None)
    
    if "melody" in project_dict:
        project_dict["melody"].setdefault("polyphonic_source", False)
        project_dict["melody"].setdefault("reduction_method", None)
    
    project_dict["schema_version"] = "1.1"
    return project_dict
```

### 2.2 Downgrading v1.1 → v1.0 (Lossy)

```python
def downgrade_v11_to_v1(project_dict: dict) -> dict:
    """Remove v1.1 fields. Loses polyphonic provenance."""
    for key in ["polyphonic_reduction", "reduction_strategy", "polyphonic_provenance"]:
        project_dict.pop(key, None)
    
    if "melody" in project_dict and "events" in project_dict["melody"]:
        for event in project_dict["melody"]["events"]:
            event.pop("original_chord", None)
            event.pop("reduction_strategy", None)
    
    if "melody" in project_dict:
        project_dict["melody"].pop("polyphonic_source", None)
        project_dict["melody"].pop("reduction_method", None)
    
    project_dict["schema_version"] = "1.0"
    return project_dict
```

**Warning**: Downgrade loses polyphonic provenance. Not recommended.

---

## 3. v2.0 Schema (Breaking Change — Approach C: Multi-Lane)

### 3.1 Timeline
- **Not in M9**. Target: M11+ after dedicated test track funding.
- Requires major version (v2.0) per stability policy (AGENTS.md).

### 3.2 Core Schema Changes

```python
# REPLACES Melody in v2.0
class Score(BaseModel):
    """Multi-lane polyphonic score."""

    schema_version: Literal["2.0"] = "2.0"
    score_id: str
    lanes: list[LaneMelody]
    sync_tolerance_m: float = 0.01  # Max chainage misalignment between lanes
    global_speed_m_s: float  # All lanes share speed
    global_width_m: float  # All lanes share groove width
    global_depth_m: float  # All lanes share groove depth


class LaneMelody(BaseModel):
    lane_id: int  # 1-based, left to right
    events: list[MusicalEvent]  # Reuses v1.1 MusicalEvent (with original_chord)
    # Lane-specific overrides (optional)
    speed_m_s: float | None = None
    width_m: float | None = None
    depth_m: float | None = None
```

### 3.3 Layout Output

```python
@dataclass(frozen=True)
class LayoutPerLane:
    lane_id: int
    layout: Layout  # Reuses v1.0 Layout
    geometry_hash: str


@dataclass(frozen=True)
class MultiLaneLayout:
    lanes: tuple[LayoutPerLane, ...]
    combined_hash: str  # Hash of concatenated per-lane chainage.csv
    sync_report: SyncReport
```

### 3.4 ProjectFile v2.0

```python
class ProjectFileV2(BaseModel):
    schema_version: Literal["2.0"] = "2.0"
    # ... metadata fields ...
    score: Score
    design_parameters: DesignParametersRecord  # Extended with per-lane overrides
    calibration: CalibrationRecord
    constraints: ConstraintSummaryRecord  # Includes cross-lane constraints
    transformations: TransformationSummaryRecord
    geometry: MultiLaneGeometryRecord  # Per-lane paths + hashes
    safety_notice: str
```

### 3.5 Migration v1.1 → v2.0

```python
def migrate_v11_to_v2(project_v11: ProjectFile) -> ProjectFileV2:
    """Convert single-lane melody to single-lane score (trivial)."""
    lane = LaneMelody(
        lane_id=1,
        events=project_v11.melody.events,
    )
    score = Score(
        score_id=project_v11.melody.melody_id,
        lanes=[lane],
        sync_tolerance_m=0.01,
        global_speed_m_s=project_v11.design_parameters.target_speed_m_s,
        global_width_m=project_v11.design_parameters.groove_width_m,
        global_depth_m=project_v11.design_parameters.groove_depth_m,
    )
    # ... build ProjectFileV2 ...
```

---

## 4. Version Compatibility Matrix

| Operation | v1.0 Project | v1.1 Project | v2.0 Project |
|-----------|--------------|--------------|--------------|
| `road reproduce` (v1.0) | ✓ | ✗ (schema_version) | ✗ |
| `road reproduce` (v1.1) | ✓ (auto-migrate) | ✓ | ✗ |
| `road reproduce` (v2.0) | ✓ (auto-migrate) | ✓ (auto-migrate) | ✓ |
| `road compile` (v1.1) | ✓ | ✓ | ✗ |
| `road compile` (v2.0) | ✓ (to single-lane Score) | ✓ (to single-lane Score) | ✓ |

---

## 5. Implementation Checklist for M9 (v1.1)

- [ ] Add `original_chord`, `reduction_strategy` to `MusicalEvent`
- [ ] Add `polyphonic_source`, `reduction_method` to `Melody`
- [ ] Add `polyphonic_reduction`, `reduction_strategy`, `polyphonic_provenance` to `DesignParametersRecord` and `ProjectFile`
- [ ] Update CSV/JSON ingestion to parse `original_chord` column
- [ ] Update `compile_layout` to pass through chord metadata to segments
- [ ] Update SVG export with optional chord tooltip
- [ ] Add `chord_metadata.csv` export (optional)
- [ ] Add migration functions in `project/migration.py`
- [ ] Add tests: v1.0 project loads in v1.1, reproduces; v1.1 project with chords round-trips
- [ ] Update docs/project-file-schema.md for v1.1

---

## 6. Safety Banner Compliance

All v1.1 and v2.0 schema changes maintain:
- `safety_notice` field mandatory and validated against `get_safety_banner()`
- No construction-authorization fields added
- Theoretical proposal language preserved in all exports

---

**End of Schema Evolution Document.**