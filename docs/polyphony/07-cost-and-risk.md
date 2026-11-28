# Cost and Risk Analysis: Polyphonic Musical Roads (Approach B Primary, C Tier 2)

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

This document analyzes engineering, mechanical, acoustic, perceptual, and compatibility risks for the chosen Approach B (Perceptual Reduction) as M9 primary, with Approach C (Multi-Lane) as documented Tier 2 future.

---

## 1. Engineering Risks

### 1.1 Software Engineering

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Schema migration bugs (v1.0 → v1.1) | Medium | High (reproducibility breaks) | Comprehensive round-trip tests; migration functions tested in isolation |
| Constraint checker regression | Low | Medium | All 354 existing tests must pass; new SC04 tested independently |
| Export format changes break consumers | Low | Medium | SVG/CSV backward compatible; chord_metadata.csv is additive |
| Determinism violation | Low | Critical | Property tests on compile_layout; hash verification in CI |

### 1.2 System Integration

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Transcription pipeline doesn't produce chords | High | Low (out of scope) | Document clearly: transcription → monophonic only; polyphonic requires manual entry |
| Optimizer doesn't understand chords | Medium | Low | Optimizer operates on reduced melody (unchanged); documented limitation |
| FEM adapter receives reduced melody only | None | None | FEM adapter unchanged — receives same Layout |

---

## 2. Mechanical Risks

### 2.1 Pavement Integrity (Approach B)

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Reduced melody still violates HC04 | Low | High | HC04 unchanged; optimizer already handles infeasible frequencies |
| Groove depth/width constraints violated | Low | High | HC02/HC03 unchanged; FEM-confirmed by 2024 FEM study |
| Manufacturing tolerance on reduced pattern | Low | Medium | Standard cold planer tolerances apply (±2 mm per SC01) |

**Assessment**: **No new mechanical risks** vs v1.0. Approach B uses identical groove physics.

### 2.2 Mechanical Risks (Approach C — Tier 2)

| Risk | Likelihood | Impact | Notes |
|------|------------|--------|-------|
| Cross-lane vibration coupling | Medium | High | Not modeled in 2024 FEM; needs new study |
| Differential settlement between lanes | Medium | High | 4× lane width → subgrade variability |
| Drainage design for 14 m+ width | High | Medium | Standard highway engineering; known solutions |
| Lane marking durability in grooved lanes | Medium | Medium | Grooves may wear markings faster |

---

## 3. Acoustic Risks

### 3.1 Approach B (Perceptual Reduction)

| Risk | Likelihood | Impact | Evidence |
|------|------------|--------|----------|
| **Harmony completely lost** (major→minor indistinguishable) | **Certain** | **High** | I1: Missing fundamental unreliable in tire noise; I3: Single note has no chord quality |
| **Inversions lost** (root position only) | **Certain** | Medium | Reduction strategy = root/bass note |
| **Extensions lost** (7th, 9th, etc.) | **Certain** | Medium | SC04 warns but cannot recover |
| **Voice leading not represented** | **Certain** | High | Each chord reduced independently; no horizontal harmonic context |
| **Speed changes absolute pitch but not intervals** | N/A | Low | Same as v1.0 — intervals preserved, absolute pitch shifts |

**Critical**: Users **will** be disappointed if they expect true chords. Must document prominently:
> "Perceptual reduction: only the root/bass pitch is reproduced. Harmonic content (major/minor, inversions, extensions) is NOT encoded in the groove pattern."

### 3.2 Approach C (Multi-Lane — Tier 2)

| Risk | Likelihood | Impact | Notes |
|------|------------|--------|-------|
| True polyphonic fidelity achievable | High (if built) | High | Each lane = independent voice |
| Cross-lane acoustic interference | Unknown | Medium | No literature; needs measurement |
| Vehicle straddling perception | Unknown | Medium | Driver hears blend of lanes — untested |

---

## 4. Perceptual Risks

### 4.1 Driver Experience (Approach B)

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Melody recognizable but "thin" | High | Medium | Expected; document as limitation |
| Rapid chord changes sound like fast melody | High | Medium | SC02 (100 ms min duration) helps |
| Dissonant chords reduced to single note → less jarring | Medium | Low | May actually improve safety (less distraction) |
| Familiar hymns unrecognizable without harmony | High | High | **Major UX risk** — manage expectations |

### 4.2 Safety Perception

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Drivers misinterpret reduced melody as speed cue | Low | High | Safety banner on all outputs; no speed-coding in melody |
| Polyphonic reduction creates unexpected frequencies | None | N/A | Physics unchanged — only root frequency produced |

---

## 5. Compatibility Risks

### 5.1 v1.0 Project Compatibility

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| `road reproduce` fails on v1.0 projects | **Zero** | N/A | Auto-migration in loader; tested in CI |
| v1.0 `project.json` rejected by v1.1 schema | **Zero** | N/A | New fields optional with defaults |
| Geometry hash changes for same melody | **Zero** | N/A | `compile_layout` unchanged for monophonic |

### 5.2 Tooling Compatibility

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| CSV consumers break on new `original_chord` column | Low | Medium | Column is optional; document in CSV spec |
| SVG consumers break on new attributes | Low | Low | Attributes are `data-*` (valid HTML5) |
| FEM adapter breaks | None | None | Unchanged interface |

### 5.3 Documentation Compatibility

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| `docs/constraint-rules.md` stability policy violated | **Zero** | N/A | Only soft constraint added |
| `docs/project-file-schema.md` outdated | Medium | Low | Updated in M9 checklist |

---

## 6. Cost Estimates

### 6.1 M9 Implementation (Approach B)

| Component | Effort | Cost Category |
|-----------|--------|---------------|
| Schema changes (MusicalEvent, Melody, ProjectFile) | 1 week | Dev |
| CSV/JSON ingestion + chord parsing | 3 days | Dev |
| SC04 constraint implementation + tests | 1 week | Dev |
| Export updates (SVG tooltip, chord_metadata.csv) | 3 days | Dev |
| Migration functions + tests | 2 days | Dev |
| Documentation updates (4 files) | 3 days | Dev |
| Test implementation (unit + integration + property + guard) | 2 weeks | Dev |
| CI integration + verification | 2 days | Dev |
| **Total** | **~4.5 weeks** | **1 engineer** |

### 6.2 Tier 2 (Approach C — Future)

| Component | Effort | Cost Category |
|-----------|--------|---------------|
| Score/LaneMelody schema (v2.0) | 2 weeks | Dev |
| Multi-lane compiler + sync | 3 weeks | Dev |
| Cross-lane constraints (HC06-HC08) | 2 weeks | Dev + FEM |
| Multi-lane export (SVG, CSV×N, project.json) | 2 weeks | Dev |
| FEM study for cross-lane coupling | 8–12 weeks | Research |
| Cold planer drum fabrication (4 drums) | 8–12 weeks | Manufacturing ($200k–400k) |
| Test track construction (4 lanes) | 12–24 weeks | Civil ($500k–2M) |
| **Total** | **6–12 months** | **Team + capital** |

---

## 7. Risk Register Summary

| ID | Risk | Approach | Likelihood | Impact | Status |
|----|------|----------|------------|--------|--------|
| R1 | Harmony loss disappoints users | B | Certain | High | **Accepted** — documented limitation |
| R2 | v1.0 reproducibility broken | B | Zero | Critical | **Mitigated** — auto-migration tested |
| R3 | SC04 false positives annoy users | B | Low | Medium | **Mitigated** — tunable thresholds |
| R4 | Transcription can't produce chords | B | High | Low | **Accepted** — manual entry only |
| R5 | Multi-lane not feasible for public roads | C | High | High | **Deferred** — Tier 2 for test tracks only |
| R6 | Cross-lane vibration unknown | C | Unknown | High | **Research needed** — Tier 2 gate |
| R7 | Manufacturing can't do variable spacing | A/D | Certain | Critical | **Rejected** — Approaches A/D not chosen |
| R8 | Arpeggiation doesn't fuse to chords | A | Certain | Critical | **Rejected** — Approach A not chosen |

---

## 8. Go/No-Go Criteria for M9

**Go** if:
- [ ] All test plan criteria met (06-test-plan.md)
- [ ] v1.0 reference project reproduces exactly
- [ ] No new hard constraints added
- [ ] Safety banner on all new outputs
- [ ] Documentation updated

**No-Go** if:
- Any guard test fails
- `road reproduce` fails on reference project
- New hard constraint introduced
- Determinism violated (hash mismatch)

---

## 9. Recommendation

**Proceed with M9 (Approach B)**. The engineering risk is low (backward compatible, no new physics), cost is contained (~4.5 engineer-weeks), and the perceptual limitation is explicit and documented.

**Defer Approach C** to a funded test-track project. Do not commit to multi-lane in the core library without:
1. FEM study for cross-lane coupling
2. Manufacturing validation (4 custom drums)
3. Test track partner commitment

**Reject Approaches A and D** permanently for public-road scope. Document as "research directions" only.

---

**End of Cost and Risk Analysis.**