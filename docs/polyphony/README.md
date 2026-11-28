# Polyphonic Musical Roads — Design Study (Milestone 8)

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

---

## Overview

This directory contains the complete Milestone 8 design study for adding polyphonic support to the Audio-to-Musical-Road system. Milestone 7 (v1.0) delivers a fully validated monophonic system. This study investigates four approaches for polyphony and recommends one for Milestone 9 implementation.

**Status**: **PROPOSED** — awaiting human review of the Architecture Decision Record.

---

## Documents

| # | File | Purpose |
|---|------|---------|
| 01 | `01-problem-statement.md` | Why polyphony is needed, why excluded from v1.0, technical challenges |
| 02 | `02-candidate-approaches.md` | Detailed analysis of Approaches A–D across mechanical, acoustic, constraint, implementation dimensions |
| 03 | `03-decision-record.md` | **Architecture Decision Record** — recommends Approach B (Perceptual Reduction) for M9, Approach C (Multi-Lane) as Tier 2. Status: PROPOSED. |
| 04 | `04-schema-evolution.md` | v1.0 → v1.1 migration (backward compatible) for Approach B; v1.1 → v2.0 path for Approach C |
| 05 | `05-constraint-additions.md` | New constraint SC04 (Polyphonic Reduction Fidelity Warning) — only soft constraint added |
| 06 | `06-test-plan.md` | Complete M9 test specification (unit, integration, property, guard, performance) |
| 07 | `07-cost-and-risk.md` | Engineering, mechanical, acoustic, perceptual, compatibility risks + cost estimates |
| 08 | `08-recommendation-summary.md` | One-page executive summary for stakeholders |
| — | `investigation-findings.md` | Raw evidence from investigation tasks I1–I6 (cited in ADR) |

---

## Recommended Approach: B — Perceptual Reduction

### What It Does
- Accepts polyphonic input (CSV/JSON with `original_chord` field)
- Reduces each chord to a single root/bass note for groove generation
- Preserves full chord provenance in exports (`project.json`, `chord_metadata.csv`, SVG)
- Warns via SC04 when harmonic loss is significant

### What It Does NOT Do
- ❌ Reproduce true chords (major/minor sound identical)
- ❌ Encode inversions, extensions, voice leading
- ❌ Require new hardware or manufacturing

### Why It Wins
| Criterion | Approach B |
|-----------|------------|
| Backward compatibility | ✅ 100% (v1.0 projects reproduce) |
| Manufacturing | ✅ Standard cold planer |
| Physics validation | ✅ 2024 FEM study applies |
| Implementation effort | ✅ ~4.5 engineer-weeks |
| Constraint stability | ✅ Only 1 soft constraint (v1.x policy) |
| Safety boundary | ✅ Maintained |

---

## Rejected Approaches

| Approach | Fatal Flaw |
|----------|------------|
| **A: Arpeggiation** | Fusion threshold exceeded at legal speeds (I3); not manufacturable with standard equipment (I4); violates HC04 |
| **D: Perceptual Optimization** | No physics model; no literature; not manufacturable; 20+ week research project |
| **C: Multi-Lane** | (Not rejected — **deferred as Tier 2**) Highest fidelity but requires v2.0, FEM study, custom drums ($200k+), test track ($500k+) |

---

## Next Steps

1. **Review ADR** (`03-decision-record.md`) — change status from PROPOSED to ACCEPTED or REJECTED
2. **If ACCEPTED**: Begin M9 implementation per `04-schema-evolution.md`, `05-constraint-additions.md`, `06-test-plan.md`
3. **If REJECTED**: New ADR required with alternative recommendation

---

## Safety Boundary (Non-Negotiable)

**Every document in this directory carries the safety banner.** This software produces theoretical proposals only. It does not authorize, approve, or certify any public-road installation. All outputs must be independently verified by qualified professionals before any construction activity.

Per `SECURITY.md`:
- The safety banner must never be removed, softened, or localized away
- No CAD-native construction formats (DXF/DWG) in v1
- Transcription output never committed to geometry pipeline without human confirmation
- No secrets, no network calls at import, pinned dependencies in `uv.lock`

---

## Related Files

| File | Location |
|------|----------|
| Project AGENTS.md | `../AGENTS.md` |
| Physics derivation | `../physics-derivation.md` |
| Constraint rules | `../constraint-rules.md` |
| Project file schema | `../project-file-schema.md` |
| Security boundary | `../../SECURITY.md` |
| Milestone tasks | `../../TASKS.md` |
| v1.0 reference project | `../../examples/reference_project/project.json` |

---

## Version History

| Version | Date | Author | Change |
|---------|------|--------|--------|
| 0.1 | 2026-11-28 | Kilo | Initial design study complete |

---

**End of Polyphony Design Study Entry Point.**