# Constraint Additions for Polyphonic Support (Approach B: Perceptual Reduction)

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

This document specifies the new constraints required for Milestone 9 (Approach B). Per the decision record, only **soft constraints** are added to maintain v1.x stability policy.

---

## 1. New Soft Constraint: SC04 — Polyphonic Reduction Fidelity Warning

### 1.1 Specification

| Field | Value |
|-------|-------|
| **ID** | SC04 |
| **Name** | `polyphonic_reduction_fidelity` |
| **Severity** | WARN |
| **Source** | Project decision: perceptual reduction loses harmonic content; warn when loss is significant |
| **Applies to** | Per event with `original_chord` present |

### 1.2 Trigger Conditions

A warning is emitted for an event when **any** of the following are true:

1. **Chord complexity**: `len(original_chord) > 3` (more than triad)
2. **Interval span**: `max(original_chord) / min(original_chord) > 2.0` (span > 1 octave)
3. **Quality ambiguity**: Chord contains both major and minor third (e.g., [C, E, Eb] — mixed quality)
4. **Extension present**: Chord contains 7th, 9th, 11th, or 13th above root (detected via semitone intervals: 10, 14, 17, 21 semitones from root)
5. **Inversion not root position**: `pitch_hz != min(original_chord)` (reduced pitch is not the bass/root)

### 1.3 Warning Message Template

```
Polyphonic reduction fidelity warning for event {event_id}:
  Original chord: {n} notes, {span_semitones:.1f} semitones span
  Reduced to: {pitch_hz:.2f} Hz ({midi_note})
  Issues: {comma-separated list of triggered conditions}
  Perceptual note: Harmonic content (major/minor/extensions/inversions) not reproduced in groove pattern.
```

### 1.4 Implementation

```python
# In src/audio_musical_road/constraints/rules.py


def check_polyphonic_reduction_fidelity(
    layout: Layout,
    params: DesignParameters,
    melody: Melody,
) -> RuleOutcome:
    """Warn when polyphonic reduction loses significant harmonic information."""
    results: list[ConstraintResult] = []

    for segment in layout.segments:
        event = segment.event
        if event.original_chord is None:
            continue

        chord = sorted(event.original_chord)
        issues: list[str] = []

        # Condition 1: Complexity
        if len(chord) > 3:
            issues.append(f"complex_chord({len(chord)}_notes)")

        # Condition 2: Interval span
        span_ratio = chord[-1] / chord[0]
        span_semitones = 12 * math.log2(span_ratio)
        if span_ratio > 2.0:
            issues.append(f"wide_span({span_semitones:.1f}_st)")

        # Condition 3: Quality ambiguity (both major and minor third)
        root = chord[0]
        thirds = [
            c
            for c in chord
            if abs(12 * math.log2(c / root) - 4) < 0.5  # major 3rd
            or abs(12 * math.log2(c / root) - 3) < 0.5
        ]  # minor 3rd
        if len(thirds) >= 2:
            issues.append("mixed_quality")

        # Condition 4: Extensions
        for c in chord[1:]:
            interval_st = 12 * math.log2(c / root)
            if (
                abs(interval_st - 10) < 0.5
                or abs(interval_st - 14) < 0.5
                or abs(interval_st - 17) < 0.5
                or abs(interval_st - 21) < 0.5
            ):
                issues.append("extension_present")
                break

        # Condition 5: Not root position
        if abs(event.pitch_hz - root) > 0.01:
            issues.append("non_root_position")

        if issues:
            results.append(
                ConstraintResult(
                    rule_name="polyphonic_reduction_fidelity",
                    severity=Severity.WARN,
                    message=(
                        f"Polyphonic reduction fidelity warning for event {event.id}: "
                        f"Original chord: {len(chord)} notes, {span_semitones:.1f} st span; "
                        f"Reduced to {event.pitch_hz:.2f} Hz; "
                        f"Issues: {', '.join(issues)}"
                    ),
                    offending_value=float(len(chord)),
                    limit=3.0,
                    source=(
                        "Project decision: perceptual reduction loses harmonic content; "
                        "warn when loss is significant"
                    ),
                )
            )

    return RuleOutcome(rule_name="polyphonic_reduction_fidelity", results=tuple(results))
```

### 1.5 DesignParameters Addition

```python
@dataclass(frozen=True)
class DesignParameters:
    # ... existing fields ...

    # NEW for SC04
    max_chord_complexity: int = 3  # Warn if more notes
    max_chord_span_semitones: float = 12.0  # Warn if span > 1 octave
    warn_on_extension: bool = True
    warn_on_non_root: bool = True
    warn_on_mixed_quality: bool = True
```

---

## 2. Existing Constraint Interactions

### 2.1 HC04 (repetition_distance_min) — Unchanged
- Applies to reduced melody's `pitch_hz` only
- `original_chord` does not affect groove spacing calculation

### 2.2 SC03 (large_interval) — Enhanced
- Now checks intervals between **reduced** pitches (unchanged behavior)
- **New**: Also logs original chord intervals in warning context for provenance

### 2.3 SC02 (note_duration_minimum) — Unchanged
- Applies to event `duration_s` (unchanged)

---

## 3. Constraint Stability Policy Compliance

Per `docs/constraint-rules.md` Stability Policy:

| Policy Rule | Compliance |
|-------------|------------|
| Rule IDs stable within major version | ✓ SC04 added in v1.1 (minor) |
| Rule semantics stable | ✓ SC04 is new, no existing rule changed |
| New rules allowed in minor versions | ✓ v1.1 is minor |
| Threshold values fixed per version | ✓ Defaults in `DesignParameters` are v1.1 constants |
| Calibration updates create new rule IDs | N/A (no calibration for SC04) |

**No hard constraints added** — v1.x stability maintained.

---

## 4. Testing Requirements

### 4.1 Unit Tests (New)

| Test | Fixture | Expected |
|------|---------|----------|
| `test_sc04_complex_chord` | Event with 4-note chord | WARN |
| `test_sc04_wide_span` | Event with chord spanning >12 st | WARN |
| `test_sc04_mixed_quality` | Event with [C, E, Eb] | WARN |
| `test_sc04_extension` | Event with dominant 7th | WARN |
| `test_sc04_non_root` | Event reduced to 3rd not root | WARN |
| `test_sc04_clean_triad` | Event with [C, E, G] reduced to C | PASS (no warn) |
| `test_sc04_no_chord` | Regular monophonic event | PASS (no warn) |

### 4.2 Integration Tests

| Test | Scenario | Expected |
|------|----------|----------|
| `test_compile_with_chord_metadata` | Melody with `original_chord` | Layout compiles, segments carry metadata |
| `test_export_includes_chord_warnings` | Project with complex chords | Validation report includes SC04 warnings |
| `test_reproduce_preserves_chord_metadata` | Round-trip v1.1 project | `original_chord` preserved in hash |

---

## 5. Documentation Updates

- `docs/constraint-rules.md`: Add SC04 to soft constraints table
- `docs/validation-report.md`: Document SC04 in report template
- `docs/error-catalog.md`: No new errors (soft constraint only)

---

## 6. Future Constraints (v2.0 — Approach C: Multi-Lane)

*Documented here for continuity; not implemented in M9.*

| ID | Name | Type | Description |
|----|------|------|-------------|
| HC06 | `cross_lane_sync` | HARD | Chainage alignment between lanes ≤ `sync_tolerance_m` |
| HC07 | `max_total_width` | HARD | Sum of lane widths + shoulders ≤ project limit |
| HC08 | `lane_coupling_limit` | HARD | Cross-lane vibration coupling < threshold (requires FEM) |
| SC04 | `lane_balance` | SOFT | Per-lane groove density within 20% of each other |

These **will require v2.0** (major version) per stability policy.

---

**End of Constraint Additions Document.**