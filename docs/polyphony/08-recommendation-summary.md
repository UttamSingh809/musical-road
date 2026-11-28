# Polyphonic Musical Roads — Recommendation Summary

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

---

## Executive Summary

**Milestone 8 (Design Study)** completes the investigation of four approaches for polyphonic musical roads. **Approach B (Perceptual Reduction)** is recommended for **Milestone 9 implementation**. Approach C (Multi-Lane) is documented as a Tier 2 future capability for dedicated test tracks. Approaches A (Arpeggiation) and D (Perceptual Optimization) are rejected.

---

## The Problem

v1.0 (Milestone 7) supports only **monophonic** melodies — one note at a time. Real music (hymns, chorales, folk songs) is polyphonic. Users cannot encode multi-voice music.

---

## Four Approaches Analyzed

| Approach | Concept | Feasibility | Verdict |
|----------|---------|-------------|---------|
| **A: Arpeggiation** | Rapid note sequence on single lane | ❌ Fusion threshold exceeded at legal speeds; not manufacturable with standard equipment; violates HC04 | **Rejected** |
| **B: Perceptual Reduction** | Single root note represents chord | ✅ Minimal schema change; standard manufacturing; FEM-confirmed physics; v1.x compatible | **Chosen for M9** |
| **C: Multi-Lane** | One lane per voice | ✅ True polyphony; per-lane FEM valid; but 4× civil cost; breaking schema | **Tier 2 (future)** |
| **D: Perceptual Optimization** | Engineered groove pattern for chord spectrum | ❌ No physics model; no literature; not manufacturable; research project | **Rejected** |

---

## Key Evidence (Investigations I1–I6)

- **I1 Literature**: No polyphonic musical roads deployed; missing fundamental unreliable in tire noise
- **I2 FEM**: 2024 study only validates periodic grooves — applies to B and C (per-lane), not A or D
- **I3 Perception**: Arpeggiation at 60 km/h = 69 notes/sec; fusion threshold = 20–30 notes/sec → **A fails**
- **I4 Manufacturing**: Cold planers need fixed drums → variable spacing (A, D) requires custom tooling ($50k–100k, 8–12 weeks); periodic (B, C) uses standard equipment
- **I5 Schema**: B = 1–2 weeks (additive); C = 8–12 weeks (breaking v2.0); D = 20+ weeks (new physics)
- **I6 Constraints**: B adds 1 soft constraint (SC04); C adds 3 hard constraints (requires v2.0); A/D add 3+ hard constraints

---

## Recommended: Approach B — Perceptual Reduction

### What It Delivers (M9)
- Polyphonic CSV/JSON input with `original_chord` metadata
- Each chord reduced to root/bass note for groove generation
- Full provenance: original chord stored in `project.json`, `chord_metadata.csv`, SVG tooltips
- SC04 warning when harmonic loss is significant (complex chords, extensions, inversions)
- **100% backward compatible** — v1.0 projects reproduce identically

### What It Does NOT Deliver
- True chords (major/minor indistinguishable)
- Inversions, extensions, voice leading
- Harmonic timbre

> **Explicit user-facing notice**: "Perceptual reduction — harmonic content not reproduced."

### Implementation Cost
- **~4.5 engineer-weeks**
- Zero new hard constraints
- All 354 v1.0 tests pass unchanged
- Safety boundary maintained

---

## Tier 2: Approach C — Multi-Lane (Future)

For dedicated test tracks with funding:
- True 4-voice polyphony (SATB)
- Per-lane FEM-confirmed
- Requires: v2.0 schema, 3 new hard constraints, FEM study, 4 custom drums (~$200k–400k), test track construction (~$500k–2M)
- **Timeline**: 6–12 months from funding

---

## Risk Summary

| Risk | Approach | Status |
|------|----------|--------|
| User disappointment (no true chords) | B | **Accepted** — prominently documented |
| v1.0 reproducibility broken | B | **Mitigated** — auto-migration, tested |
| Manufacturing infeasible | A, D | **Rejected** — approaches not chosen |
| Cross-lane vibration unknown | C | **Deferred** — Tier 2 gate |

---

## Next Steps

1. **Human reviewer**: Change ADR status from PROPOSED → ACCEPTED
2. **M9 Sprint**: Implement Approach B per 04-schema-evolution.md, 05-constraint-additions.md, 06-test-plan.md
3. **Documentation**: Update README.md, onboarding.md, constraint-rules.md, project-file-schema.md
4. **Release**: v1.1 with polyphonic reduction

---

## Files in This Design Study

| File | Purpose |
|------|---------|
| `01-problem-statement.md` | Why polyphony, why excluded from v1.0 |
| `02-candidate-approaches.md` | Detailed analysis of A/B/C/D |
| `03-decision-record.md` | ADR with PROPOSED status, rationale citing I1–I6 |
| `04-schema-evolution.md` | v1.0→v1.1 migration (B); v1.1→v2.0 path (C) |
| `05-constraint-additions.md` | SC04 specification (only new constraint) |
| `06-test-plan.md` | Complete M9 test specification |
| `07-cost-and-risk.md` | Engineering/mechanical/acoustic/perceptual/compatibility risks |
| `08-recommendation-summary.md` | This document — one-page executive summary |
| `investigation-findings.md` | Raw evidence from I1–I6 |
| `README.md` | Entry point (this file's companion) |

---

**Decision Authority**: Human reviewer moves ADR (03-decision-record.md) to **ACCEPTED** or **REJECTED**.

**Safety Boundary**: All outputs remain theoretical proposals. No construction authorization.