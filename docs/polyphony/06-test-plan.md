# Milestone 9 Test Plan: Polyphonic Reduction (Approach B)

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

This document specifies the test requirements for Milestone 9 implementation of Approach B (Perceptual Reduction). All tests must pass before M9 can be declared complete.

---

## 1. Test Categories

| Category | Target | Framework |
|----------|--------|-----------|
| Unit tests | Individual functions/classes | `pytest` + `hypothesis` |
| Integration tests | End-to-end pipeline | `pytest` |
| Property tests | Determinism, round-trip, invariants | `hypothesis` |
| Dimensional tests | Unit correctness | Custom (see `.claude/rules/physics-units.md`) |
| Guard tests | Architecture, safety boundary | Existing M7 guard tests + new |
| Regression tests | v1.0 compatibility | `road reproduce` on reference project |

---

## 2. Unit Tests (New for M9)

### 2.1 Schema Tests (`tests/melody/test_schemas_v11.py`)

```python
# Test cases:
def test_musical_event_with_original_chord_valid():
    """Event with original_chord and reduction_strategy is valid."""


def test_musical_event_original_chord_validation():
    """original_chord must have >=2 positive pitches."""


def test_musical_event_pitch_in_chord():
    """pitch_hz must be one of original_chord values."""


def test_musical_event_reduction_strategy_required():
    """If original_chord present, reduction_strategy required."""


def test_melody_polyphonic_source_flag():
    """polyphonic_source and reduction_method fields work."""


def test_melody_backward_compatible():
    """v1.0 melody (no chord fields) still validates as v1.1."""
```

### 2.2 Constraint Tests (`tests/constraints/test_rules_sc04.py`)

```python
# Fixtures: one passing, one failing per condition
@pytest.fixture
def clean_triad_event():
    return MusicalEvent(..., original_chord=[261.6, 329.6, 392.0], pitch_hz=261.6, ...)

@pytest.fixture
def complex_chord_event():
    return MusicalEvent(..., original_chord=[261.6, 329.6, 392.0, 466.2], pitch_hz=261.6, ...)

@pytest.fixture
def wide_span_chord_event():
    return MusicalEvent(..., original_chord=[130.8, 523.2], pitch_hz=130.8, ...)

@pytest.fixture
def mixed_quality_chord_event():
    return MusicalEvent(..., original_chord=[261.6, 329.6, 311.1], pitch_hz=261.6, ...)  # E and Eb

@pytest.fixture
def extension_chord_event():
    return MusicalEvent(..., original_chord=[261.6, 329.6, 392.0, 466.2], pitch_hz=261.6, ...)  # dom7

@pytest.fixture
def non_root_event():
    return MusicalEvent(..., original_chord=[261.6, 329.6, 392.0], pitch_hz=329.6, ...)  # reduced to 3rd

# Tests:
def test_sc04_clean_triad_no_warn(clean_triad_event):
    result = check_polyphonic_reduction_fidelity(layout, params, melody)
    assert len(result.results) == 0

def test_sc04_complex_chord_warn(complex_chord_event):
    result = check_polyphonic_reduction_fidelity(layout, params, melody)
    assert any("complex_chord" in r.message for r in result.results)

def test_sc04_wide_span_warn(wide_span_chord_event):
    result = check_polyphonic_reduction_fidelity(layout, params, melody)
    assert any("wide_span" in r.message for r in result.results)

def test_sc04_mixed_quality_warn(mixed_quality_chord_event):
    result = check_polyphonic_reduction_fidelity(layout, params, melody)
    assert any("mixed_quality" in r.message for r in result.results)

def test_sc04_extension_warn(extension_chord_event):
    result = check_polyphonic_reduction_fidelity(layout, params, melody)
    assert any("extension_present" in r.message for r in result.results)

def test_sc04_non_root_warn(non_root_event):
    result = check_polyphonic_reduction_fidelity(layout, params, melody)
    assert any("non_root_position" in r.message for r in result.results)
```

### 2.3 Ingestion Tests (`tests/ingest/test_polyphonic_csv.py`)

```python
def test_csv_with_original_chord_column():
    """CSV with 'original_chord' column parses correctly."""


def test_csv_original_chord_format():
    """original_chord format: semicolon-separated Hz values (e.g., '261.6;329.6;392.0')."""


def test_csv_missing_original_chord():
    """CSV without original_chord column works (backward compatible)."""


def test_json_with_original_chord():
    """JSON ingestion preserves original_chord array."""
```

### 2.4 Compile/Layout Tests (`tests/geometry/test_polyphonic_layout.py`)

```python
def test_compile_preserves_chord_metadata():
    """Segments carry original_chord and reduction_strategy from events."""


def test_compile_chord_does_not_affect_spacing():
    """Groove spacing computed from pitch_hz only, not original_chord."""


def test_compile_monophonic_unchanged():
    """v1.0 melody compiles identically in v1.1."""
```

### 2.5 Export Tests (`tests/export/test_polyphonic_export.py`)

```python
def test_svg_includes_chord_tooltip_data():
    """SVG contains data-original-chord attributes (optional)."""


def test_csv_includes_chord_metadata():
    """chord_metadata.csv exported with segment_id, original_chord_hz, reduction_strategy."""


def test_project_json_includes_polyphonic_provenance():
    """ProjectFile.polyphonic_provenance populated when melody has chords."""


def test_reproduce_v11_project():
    """v1.1 project with chords reproduces identically."""


def test_reproduce_v10_project_in_v11():
    """v1.0 reference_project.json loads and reproduces in v1.1."""
```

---

## 3. Integration Tests

### 3.1 End-to-End CLI Tests (`tests/cli/test_polyphonic_cli.py`)

```python
def test_road_compile_polyphonic_csv(tmp_path):
    """road compile polyphonic.csv --speed 50 --out out/ succeeds."""


def test_road_optimize_polyphonic():
    """Optimizer works on reduced melody (unchanged behavior)."""


def test_road_export_polyphonic():
    """Export produces SVG, chainage.csv, chord_metadata.csv, project.json."""


def test_road_validate_polyphonic():
    """Validation report includes SC04 warnings."""


def test_road_reproduce_polyphonic():
    """Reproduce works on polyphonic project."""
```

### 3.2 Reference Melody Test

```python
def test_reference_melody_still_works():
    """examples/reference_melody.csv (monophonic) compiles, exports, reproduces."""
```

---

## 4. Property Tests (Hypothesis)

### 4.1 Schema Round-Trip

```python
@given(polyphonic_melody_strategy())
def test_melody_round_trip_json(melody: Melody):
    """Melody with chords serializes and deserializes identically."""
    json_str = melody.model_dump_json()
    restored = Melody.model_validate_json(json_str)
    assert restored == melody


@given(polyphonic_melody_strategy())
def test_melody_round_trip_csv(melody: Melody):
    """Melody with chords writes and reads CSV identically."""
    # ... CSV round-trip ...
```

### 4.2 Determinism

```python
@given(
    polyphonic_melody_strategy(),
    st.floats(11.1, 16.7),
    st.floats(0.02, 0.05),
    st.floats(0.003, 0.005),
)
def test_compile_deterministic(melody, speed, width, depth):
    """Same inputs → identical Layout (geometry_hash)."""
    layout1 = compile_layout(melody, speed, width, depth, 1.0)
    layout2 = compile_layout(melody, speed, width, depth, 1.0)
    assert layout1 == layout2
```

### 4.3 Dimensional Tests

```python
@given(polyphonic_melody_strategy())
def test_compile_units(melody):
    """All Layout fields have correct SI units."""
    layout = compile_layout(melody, 13.89, 0.025, 0.004, 1.0)
    assert layout.speed_m_s > 0  # m/s
    assert layout.groove_width_m > 0  # m
    assert layout.depth_m > 0  # m
    for seg in layout.segments:
        assert seg.spacing_m > 0  # m
        assert seg.repetition_distance_m > 0  # m
        assert seg.start_chainage_m >= 0  # m
        assert seg.end_chainage_m > seg.start_chainage_m  # m
```

---

## 5. Guard Tests (Architecture + Safety)

### 5.1 Existing Guard Tests (Must Still Pass)

All M7 guard tests must pass unchanged:
- `test_no_untyped_exceptions.py`
- `test_no_unnegated_validation_claim.py`
- `test_safety_boundary_architectural.py`
- `test_error_formatting.py`
- `test_doctor.py`
- `test_docs_in_sync.py`

### 5.2 New Guard Tests for M9

```python
# tests/test_no_chord_in_physics.py
def test_physics_functions_reject_chord_objects():
    """Physics functions (frequency_to_spacing, etc.) only accept scalar pitch_hz."""
    # frequency_to_spacing must not accept list/array


# tests/test_safety_banner_on_chord_outputs.py
def test_svg_includes_safety_banner_with_reduction_note():
    """SVG export includes safety banner + 'Perceptual reduction' note."""


def test_project_json_safety_notice_exact_match():
    """ProjectFile.safety_notice exactly matches get_safety_banner()."""


# tests/test_constraint_stability.py
def test_no_new_hard_constraints_in_v11():
    """Only SC04 (soft) added; HC01-HC05 unchanged."""
    from audio_musical_road.constraints.rules import RULES

    hard_rules = [r for r in RULES if r.__name__.startswith("check_") and "HC" in r.__doc__]
    assert len(hard_rules) == 5  # HC01-HC05 only
```

---

## 6. Performance Tests

```python
def test_compile_performance_polyphonic():
    """Compile 100-event polyphonic melody < 100ms."""


def test_reproduce_performance():
    """Reproduce reference project < 500ms."""
```

---

## 7. Test Execution Requirements

### 7.1 Commands

```bash
# Full test suite (must pass)
uv run pytest -q

# Fast test suite (no slow)
uv run pytest -q -m "not slow"

# Polyphonic-specific
uv run pytest -q tests/melody/test_schemas_v11.py
uv run pytest -q tests/constraints/test_rules_sc04.py
uv run pytest -q tests/ingest/test_polyphonic_csv.py
uv run pytest -q tests/geometry/test_polyphonic_layout.py
uv run pytest -q tests/export/test_polyphonic_export.py
uv run pytest -q tests/cli/test_polyphonic_cli.py

# Guard tests
uv run pytest -q tests/test_no_untyped_exceptions.py
uv run pytest -q tests/test_no_unnegated_validation_claim.py
uv run pytest -q tests/test_safety_boundary_architectural.py
uv run pytest -q tests/test_no_chord_in_physics.py
uv run pytest -q tests/test_safety_banner_on_chord_outputs.py
uv run pytest -q tests/test_constraint_stability.py

# Lint + format + typecheck (must pass)
uv run ruff check .
uv run ruff format --check .
uv run basedpyright src
```

### 7.2 CI Requirements

- All above commands must pass in GitHub Actions
- Test matrix: Python 3.11, 3.12 (Linux)
- Coverage threshold: ≥90% for new code

---

## 8. Reference Project Validation

```bash
# Must reproduce exactly (v1.0 reference project)
uv run road reproduce examples/reference_project/project.json
# Exit code 0, no diff
```

---

## 9. Acceptance Criteria for M9 Complete

| Criterion | Status |
|-----------|--------|
| All unit tests pass | ☐ |
| All integration tests pass | ☐ |
| All property tests pass | ☐ |
| All guard tests pass | ☐ |
| Lint clean | ☐ |
| Format clean | ☐ |
| Typecheck clean | ☐ |
| `road reproduce` on reference project passes | ☐ |
| New SC04 constraint documented in `docs/constraint-rules.md` | ☐ |
| Schema v1.1 documented in `docs/project-file-schema.md` | ☐ |
| README.md updated with polyphonic reduction usage | ☐ |
| CHANGELOG.md v1.1 section written | ☐ |

---

**End of Test Plan.**