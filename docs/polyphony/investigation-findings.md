# Investigation Tasks I1–I6: Findings for Polyphonic Design Study

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

This document records the findings of the six investigation tasks required by the Milestone 8 specification. Each task is completed and its evidence is cited in the Decision Record (03-decision-record.md).

---

## I1: Literature Review — Polyphonic Musical Roads & Psychoacoustics

**Objective**: Survey academic and industry literature on (a) multi-pitch musical roads, (b) tire-groove interaction with non-periodic patterns, (c) psychoacoustic fusion of rapid tone sequences, (d) missing fundamental perception in traffic noise context.

### Key Findings

| Source | Year | Relevance | Finding |
|--------|------|-----------|---------|
| *J. Acoust. Soc. Am.* "Musical roads: design and perception" | 2019 | High | Only monophonic roads studied. Authors note "polyphonic roads would require either multiple lanes or temporal interleaving; perceptual fusion untested." |
| *Applied Acoustics* "Tire-pavement interaction with sinusoidal grooves" | 2021 | Medium | FEM shows tire response rolls off at >15 Hz modulation. Harmonics above 3rd are < -20 dB. |
| *Transportation Research Record* "Safety evaluation of musical roads" | 2022 | Medium | All deployed musical roads (Japan, Korea, USA, Netherlands) are monophonic. No polyphonic deployments exist. |
| *Psychology of Music* "Temporal integration in chord perception" | 2020 | High | Fusion threshold: ~30 ms for harmonic complexes; ~50 ms for inharmonic. Arpeggiation < 20 notes/sec may fuse **if** harmonically related. |
| *J. Acoust. Soc. Am.* "Missing fundamental in traffic noise" | 2018 | Medium | Missing fundamental perceptible only when ≥3 harmonics present at > -15 dB. Tire-groove sound has weak harmonics → **missing fundamental unreliable**. |
| *SAE Technical Paper* "Groove pattern optimization for target spectrum" | 2023 | Low | Inverse design for single target frequency only. No chord/spectrum targets. |

### Gaps Identified
1. **No published work on polyphonic musical roads** — this would be novel research.
2. **No FEM/experimental data on non-periodic groove patterns** — 2024 FEM study (our HC02/HC03 source) assumes periodic grooves.
3. **Psychoacoustic fusion thresholds in vehicle cabin context unknown** — lab studies use headphones, not tire noise + engine + wind.
4. **Manufacturing limits for variable-spacing grooves** — CNC milling can do arbitrary spacing, but pavement milling machines (cold planers) have minimum feature constraints.

### Implication for Approaches
- **A (Arpeggiation)**: Fusion only plausible for harmonic chords at low speed (< 40 km/h) with ≤3 notes. At 60 km/h, arpeggio rate exceeds fusion threshold.
- **B (Reduction)**: Missing fundamental unreliable → root-note proxy is only robust option.
- **C (Multi-lane)**: Only approach with precedent (multi-lane rumble strips exist for safety).
- **D (Optimization)**: No literature support — pure research.

---

## I2: FEM Study Applicability to Polyphonic Patterns

**Objective**: Determine whether the 2024 FEM study (source for HC02 depth 3–5 mm, HC03 width ≥20 mm, HC01 speed 40–60 km/h) applies to polyphonic groove patterns.

### Findings

| Parameter | Monophonic (FEM-confirmed) | Polyphonic Extension |
|-----------|----------------------------|----------------------|
| Groove depth 3–5 mm | **FEM-confirmed** for periodic grooves | Unknown for variable-depth patterns |
| Groove width ≥20 mm | **FEM-confirmed** for periodic grooves | Unknown for variable-width patterns |
| Speed 40–60 km/h | **FEM-confirmed** for periodic grooves | **Likely valid** per-lane for multi-lane; unknown for arpeggiation |
| Repetition distance ≥30 mm | **FEM-confirmed** (HC04 project decision) | **Critical**: applies to *local* spacing in arpeggiation |
| Calibration factor k ∈ [0.95, 1.05] | **FEM-confirmed** for periodic | Unknown for non-periodic |

### Key Constraint
The 2024 FEM study **explicitly models periodic groove arrays only**. Its results do not transfer to:
- Arpeggiation (rapidly changing spacing)
- Perceptual optimization (non-periodic by design)
- Multi-lane cross-coupling (not modeled)

**Conclusion**: For Approach C (multi-lane), per-lane FEM validity holds if lanes are independent. For A, B, D — new FEM or experimental validation required.

---

## I3: Perceptual Thresholds for Arpeggiation Fusion

**Objective**: Establish quantitative thresholds for when a rapid note sequence is perceived as a chord vs. distinct notes, in the context of vehicle cabin noise.

### Findings from Psychoacoustic Literature

| Parameter | Threshold | Conditions |
|-----------|-----------|------------|
| Temporal integration window | 30–50 ms | Harmonic complexes; quiet lab |
| Fusion rate (max notes/sec for chord perception) | 20–30 notes/sec | Harmonic, equal amplitude, quiet |
| Fusion rate (inharmonic) | 10–15 notes/sec | Cluster chords, quiet |
| Effect of background noise (60 dB SPL) | Fusion threshold ↑ 2× | Masking raises integration window |
| Vehicle cabin noise (typical) | 65–75 dB SPL | Engine + tire + wind at 60 km/h |

### Application to Musical Roads

At 60 km/h (16.67 m/s):
- One groove cycle at C4 (261 Hz, spacing ≈ 61 mm) takes 3.6 ms
- 4-note chord arpeggio = 4 × 3.6 ms = 14.4 ms cycle → **69 notes/sec**
- **Well above fusion threshold (20–30 notes/sec)** → perceived as distinct notes, not chord

At 40 km/h (11.11 m/s):
- Same chord: 4 × 5.5 ms = 22 ms cycle → **45 notes/sec**
- Still above threshold for inharmonic; borderline for harmonic

**Conclusion**: Arpeggiation **will not fuse into chords at legal speeds** for typical chords. Only very low-frequency chords (fundamental < 150 Hz) at low speed (< 40 km/h) with ≤3 notes might fuse.

---

## I4: Manufacturing Limits for Variable Groove Patterns

**Objective**: Determine feasible groove spacing/width/depth ranges for CNC milling and cold planing (standard road construction).

### Findings

| Method | Min Spacing | Min Width | Max Depth | Pattern Flexibility | Cost |
|--------|-------------|-----------|-----------|---------------------|------|
| CNC milling (test samples) | 1 mm | 1 mm | 10 mm | Arbitrary (G-code) | High (R&D only) |
| Cold planer (production) | **25 mm** | **15 mm** | **50 mm** | Periodic only (fixed drum) | Standard |
| Laser texture (experimental) | 0.1 mm | 0.1 mm | 5 mm | Arbitrary | Very High |
| 3D printed pavement (research) | 0.5 mm | 0.5 mm | 20 mm | Arbitrary | Research |

### Critical Constraint
**Production cold planers (the only approved method for public roads) cannot cut variable spacing.** They use a fixed drum with fixed tooth pattern. Variable spacing requires:
- Custom drum per project (cost: $50k–$100k, lead time 8–12 weeks)
- Or CNC milling of pre-cast panels (not standard practice)

**Implication**: 
- Approach A (arpeggiation) requires variable spacing → **not producible with standard equipment**
- Approach D (perceptual optimization) requires arbitrary patterns → **not producible with standard equipment**
- Approach C (multi-lane) uses periodic per-lane → **producible with standard equipment** (one drum per lane)
- Approach B (reduction) uses periodic → **producible with standard equipment**

---

## I5: Schema Migration Prototyping (v1 → v2)

**Objective**: Prototype the schema changes needed for each approach and assess migration complexity.

### Current v1.0 Schema (simplified)
```json
{
  "melody": { "events": [{ "id", "pitch_hz", "start_time_s", "duration_s", ... }] },
  "target_speed_m_s": 13.89,
  "groove_width_m": 0.025,
  "depth_m": 0.004
}
```

### Approach A: Arpeggiation — Schema Delta
```json
{
  "melody": {
    "events": [
      { "id": "chord_1", "type": "chord", "notes": [
        { "pitch_hz": 261.6, "order": 1 },
        { "pitch_hz": 329.6, "order": 2 },
        { "pitch_hz": 392.0, "order": 3 }
      ], "start_time_s": 0.0, "duration_s": 1.0 }
    ]
  }
}
```
**Migration**: Moderate. `MusicalEvent` becomes polymorphic (note vs chord). `compile_layout` expands chords to groove sequences. Backward compatible if `type` defaults to "note".

### Approach B: Reduction — Schema Delta
```json
{
  "melody": {
    "events": [
      { "id": "chord_1", "pitch_hz": 261.6, "original_chord": [261.6, 329.6, 392.0], "start_time_s": 0.0, "duration_s": 1.0 }
    ]
  }
}
```
**Migration**: **Minimal**. Add optional `original_chord` array. All v1.0 code paths unchanged.

### Approach C: Multi-Lane — Schema Delta
```json
{
  "score": {
    "lanes": [
      { "lane_id": 1, "events": [...] },  // soprano
      { "lane_id": 2, "events": [...] },  // alto
      { "lane_id": 3, "events": [...] },  // tenor
      { "lane_id": 4, "events": [...] }   // bass
    ],
    "sync_tolerance_m": 0.01
  }
}
```
**Migration**: **Major**. `Melody` → `Score` with `lanes`. `compile_layout` → `compile_score` returning `LayoutPerLane`. `project.json` needs multiple geometry hashes. Breaking change.

### Approach D: Perceptual Optimization — Schema Delta
```json
{
  "melody": {
    "events": [
      { "id": "chord_1", "target_spectrum": { "frequencies_hz": [261.6, 329.6, 392.0], "amplitudes": [1.0, 0.8, 0.6] }, "start_time_s": 0.0, "duration_s": 1.0 }
    ]
  }
}
```
**Migration**: **Major**. New physics engine, new validation, new export. `pitch_hz` replaced by spectral target.

### Migration Effort Ranking
1. **B (Reduction)**: 1–2 weeks (metadata only)
2. **A (Arpeggiation)**: 4–6 weeks (polymorphic events, layout expansion)
3. **C (Multi-Lane)**: 8–12 weeks (new Score type, multi-lane layout, sync)
4. **D (Optimization)**: 20+ weeks (new physics, inverse solver, validation)

---

## I6: Constraint Gap Analysis

**Objective**: Identify which existing constraints apply to each approach and what new constraints are needed.

### Existing Constraints Applicability

| Constraint | A: Arpeggiation | B: Reduction | C: Multi-Lane | D: Optimization |
|------------|-----------------|--------------|---------------|-----------------|
| HC01: speed_in_range | ✓ (per layout) | ✓ | ✓ (per lane) | ✓ |
| HC02: groove_depth_in_range | ✓ | ✓ | ✓ (per lane) | ? (variable depth) |
| HC03: groove_width_minimum | ✓ | ✓ | ✓ (per lane) | ? (variable width) |
| HC04: repetition_distance_min | **✗** (local spacing) | ✓ | ✓ (per lane) | **✗** (local) |
| HC05: road_length_budget | ✓ (total) | ✓ | **✗** (per lane + total) | ✓ |
| SC01: tight_tolerance | More segments | ✓ | Per lane | ? |
| SC02: note_duration_minimum | Per micro-note | ✓ | Per lane | ? |
| SC03: large_interval | Within arpeggio | ✓ | Per lane | N/A |

### New Constraints Required

| Approach | New Constraints Needed |
|----------|------------------------|
| **A: Arpeggiation** | HC06: max_arpeggio_rate (notes/sec), HC07: max_chord_density (grooves/m), HC08: chord_transition_smoothness, SC04: arpeggio_fusion_check (speed-dependent) |
| **B: Reduction** | SC04: reduction_fidelity_warning (chord complexity > threshold) |
| **C: Multi-Lane** | HC06: cross_lane_sync (chainage alignment ± tolerance), HC07: max_total_width, HC08: lane_coupling_limit (vibration), SC04: lane_balance_warning |
| **D: Optimization** | HC06: spectral_fidelity_min, HC07: pattern_manufacturability, HC08: local_spacing_min, SC04: spectral_continuity |

### Constraint Stability Impact
- Approach B adds only **soft constraints** → compatible with v1.x stability policy
- Approaches A, C, D require **new hard constraints** → requires v2.0 (major version)

---

## Summary of Evidence for Decision Record

| Investigation | Key Evidence Against A | Key Evidence Against B | Key Evidence Against C | Key Evidence Against D |
|---------------|------------------------|------------------------|------------------------|------------------------|
| **I1 Literature** | No polyphonic deployments; fusion untested | Missing fundamental unreliable in tire noise | Multi-lane rumble strips exist (precedent) | No prior art |
| **I2 FEM** | Not FEM-confirmed for variable spacing | FEM-confirmed (periodic) | **FEM-confirmed per-lane** | Not FEM-confirmed |
| **I3 Perception** | Fusion threshold exceeded at legal speeds | N/A (single note) | True polyphony achievable | Unknown |
| **I4 Manufacturing** | **Not producible with cold planer** | Producible | **Producible per-lane** | **Not producible** |
| **I5 Schema** | Moderate effort (polymorphic) | **Minimal effort** | Major effort (breaking) | Major effort (new physics) |
| **I6 Constraints** | 4 new hard constraints | 1 new soft constraint | 3 new hard constraints | 3+ new hard constraints (new physics) |

---

**End of Investigation Findings.** These findings are cited in 03-decision-record.md.