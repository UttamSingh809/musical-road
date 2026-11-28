# Architecture Decision Record: Polyphonic Approach Selection

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

**Status**: PROPOSED
**Date**: 2026-11-28
**Deciders**: [Human reviewer — move to ACCEPTED or REJECTED]
**Tags**: polyphony, milestone-8, architecture

---

## Context

Milestone 7 (v1.0) delivers a complete, validated monophonic musical road system. The single most requested enhancement is polyphonic support (multiple simultaneous voices). This ADR selects **one** of four candidate approaches for Milestone 9+ implementation.

**Constraint from AGENTS.md**: "The decision record must be PROPOSED (human moves to ACCEPTED/REJECTED)."

---

## Decision

**We recommend Approach B: Perceptual Reduction (Single-Note Proxy for Chord)** as the **primary** polyphonic strategy for Milestone 9, with **Approach C: Multi-Lane** documented as a **future Tier 2** capability for dedicated test tracks.

**Approaches A (Arpeggiation) and D (Perceptual Optimization) are REJECTED for M9.**

---

## Rationale (Citing Investigation Evidence I1–I6)

### Why NOT Approach A (Arpeggiation)

| Evidence | Source | Impact |
|----------|--------|--------|
| **Fusion threshold exceeded at legal speeds** | I3: At 60 km/h, 4-note chord arpeggiates at 69 notes/sec; fusion threshold is 20–30 notes/sec | **Fundamental perceptual failure** — driver hears rapid melody, not chord |
| **Not producible with standard cold planer** | I4: Production equipment requires fixed drum; variable spacing needs custom drum ($50k–100k, 8–12 weeks) | **Manufacturing blocker** for public roads |
| **Violates HC04 (repetition_distance_min) at high frequencies** | I6: C6 (1046 Hz) → spacing ≈ 13 mm; 4× arpeggio = 52 mm cycle but local spacing < 30 mm | **Hard constraint violation** |
| **Requires 4 new hard constraints** | I6: HC06–HC08 + SC04 | **Requires v2.0** (major version break) |
| **No literature precedent** | I1: No deployed polyphonic roads use arpeggiation | **Unproven in practice** |

### Why NOT Approach D (Perceptual Optimization)

| Evidence | Source | Impact |
|----------|--------|--------|
| **No physics model for chord grooves** | I1: No published work on non-periodic groove spectra | **Research project, not engineering** |
| **FEM study does not apply** | I2: 2024 FEM only covers periodic grooves | **No validation path** |
| **Not producible with standard equipment** | I4: Arbitrary patterns require CNC/laser/3D print | **Manufacturing blocker** |
| **Requires new physics engine** | I5: 20+ weeks for inverse spectral solver | **Timeline incompatible with M9** |
| **Requires 3+ new hard constraints + new physics** | I6: HC06–HC08 + spectral validation | **Requires v2.0+ research program** |

### Why NOT Approach C (Multi-Lane) as Primary

| Evidence | Source | Impact |
|----------|--------|--------|
| **Highest civil cost** (4× lane width, drainage, marking) | I4: 14 m + shoulders vs 3.5 m | **Not retrofit-friendly**; only for new test tracks |
| **Operational complexity** (straddling or convoy) | I3: Requires precise lane positioning or multi-vehicle coordination | **Deployment barrier** |
| **Breaking schema change** | I5: `Melody` → `Score` with `lanes`; multiple geometry hashes | **Requires v2.0** |
| **3 new hard constraints** | I6: Cross-lane sync, max width, lane coupling | **Requires v2.0** |

**However**: Approach C is the **only approach with production precedent** (multi-lane rumble strips) and **per-lane FEM validity** (I2). It delivers **true polyphonic fidelity**. We keep it as Tier 2 for dedicated facilities.

### Why Approach B (Perceptual Reduction) as Primary

| Evidence | Source | Impact |
|----------|--------|--------|
| **Minimal schema change** | I5: Add optional `original_chord` field; all v1.0 code paths unchanged | **Backward compatible**; fits v1.x stability policy |
| **Producible with standard equipment** | I4: Periodic grooves per chord → single cold planer drum | **Manufacturing compatible** |
| **FEM study applies** | I2: Periodic grooves FEM-confirmed for depth/width/speed | **FEM-confirmed physics** |
| **Only 1 new soft constraint** | I6: SC04 (reduction fidelity warning) | **No hard constraint changes**; v1.x compatible |
| **Speed-invariant perception** | I3: Single note perception stable across 40–60 km/h | **Predictable UX** |
| **Lowest implementation effort** | I5: 1–2 weeks | **M9 feasible** |

### Acknowledged Limitation of Approach B

| Limitation | Mitigation |
|------------|------------|
| **Timbre/harmony lost** (major vs minor maps to same root) | Store `original_chord` in event metadata for provenance; human hears "melody + bass" approximation |
| **Missing fundamental unreliable** (I1: tire sound lacks harmonics) | Reduction strategy = **root note** (not missing fundamental); documented in schema |
| **Not true polyphony** | Explicitly documented: "Perceptual reduction — harmonic content not reproduced" in safety banner |

This is a **deliberate trade-off**: deliver *some* polyphonic capability in M9 with v1.x stability, rather than wait for v2.0 research program.

---

## Consequences

### Positive
- M9 can ship polyphonic CSV/JSON ingestion with reduction
- Existing `road compile`, `road optimize`, `road export`, `road reproduce` work unchanged
- All 354 v1.0 tests continue to pass
- Safety boundary maintained (theoretical proposal banner on all outputs)
- Constraint stability policy upheld (no new hard constraints)

### Negative
- Users expecting true chords will be disappointed
- Hymns/chorales lose harmonic character
- Inversions, extensions, voice leading not represented

### Neutral
- Transcription of polyphonic audio still requires source separation (out of scope)
- Multi-lane (Approach C) remains documented for Tier 2

---

## Migration Path to Tier 2 (Multi-Lane)

If/when a dedicated test track project funds multi-lane:
1. v2.0 schema: `Melody` → `Score` with `lanes[]`
2. v2.0 constraints: Add HC06–HC08 (cross-lane sync, width, coupling)
3. v2.0 compiler: `compile_score` → `LayoutPerLane[]`
4. v2.0 validation: Per-lane + cross-lane checks
5. v2.0 export: Multi-lane SVG, per-lane CSV, combined project.json

This ADR **does not block** Tier 2; it sequences it after M9.

---

## Validation Criteria for M9 (Approach B)

1. **Schema**: `MusicalEvent` gains optional `original_chord: list[float]` (pitch_hz of chord tones)
2. **Ingestion**: CSV/JSON parser accepts `original_chord` column/field
3. **Compile**: Uses `pitch_hz` (root/reduced note) for groove generation; stores `original_chord` in segment metadata
4. **Optimize**: Operates on reduced melody (unchanged)
5. **Export**: SVG shows reduced melody; CSV includes `original_chord` column; project.json includes chord metadata
6. **Reproduce**: Hash includes `original_chord` in event data
7. **Constraint**: New SC04 warns when `len(original_chord) > 3` or `interval_span > 12 semitones`
8. **Documentation**: README.md, onboarding.md updated with reduction semantics
9. **Safety banner**: All outputs include "Perceptual reduction — harmonic content not reproduced"

---

## References

- I1: Literature Review — `docs/polyphony/investigation-findings.md#i1-literature-review`
- I2: FEM Study Applicability — `docs/polyphony/investigation-findings.md#i2-fem-study-applicability`
- I3: Perceptual Thresholds — `docs/polyphony/investigation-findings.md#i3-perceptual-thresholds`
- I4: Manufacturing Limits — `docs/polyphony/investigation-findings.md#i4-manufacturing-limits`
- I5: Schema Migration — `docs/polyphony/investigation-findings.md#i5-schema-migration-prototyping`
- I6: Constraint Gaps — `docs/polyphony/investigation-findings.md#i6-constraint-gap-analysis`
- Candidate Approaches — `docs/polyphony/02-candidate-approaches.md`
- Problem Statement — `docs/polyphony/01-problem-statement.md`
- SECURITY.md (safety boundary)
- AGENTS.md (stability policy, determinism, units)

---

**Next Step**: Human reviewer changes status to **ACCEPTED** or **REJECTED**. If ACCEPTED, M9 implementation proceeds per validation criteria above. If REJECTED, new ADR required.