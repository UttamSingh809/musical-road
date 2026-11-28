# Candidate Approaches for Polyphonic Musical Roads

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

This document analyzes four candidate approaches (A–D) for supporting polyphony. Each approach is evaluated across mechanical, acoustic, constraint, and implementation dimensions. Findings from investigation tasks I1–I6 (recorded separately) are cited throughout.

---

## Approach A: Arpeggiation (Temporal Interleaving on Single Lane)

### Concept
Encode a chord as a rapid sequence of its constituent notes on a single lane. The vehicle traverses groove groups for note 1, note 2, note 3... in quick succession. If fast enough, the driver perceives a chord.

### Mechanical Implications
| Aspect | Analysis |
|--------|----------|
| Groove density | Increases by factor of N (number of simultaneous notes). A 4-note chord needs 4× grooves per meter. |
| Pavement integrity | **Critical risk**: 4× groove density may exceed FEM-studied 30 mm minimum repetition distance (HC04). At 60 km/h (16.67 m/s), a 4-note chord at C4 (261 Hz) requires spacing ≈ 61 mm per note. 4× = 244 mm chord cycle — feasible. But at higher frequencies (C6, 1046 Hz), spacing ≈ 13 mm per note. 4× = 52 mm cycle — **violates HC04** (30 mm minimum). |
| Transition zones | Each "note" in the arpeggio needs transition to next note. Transition length = max(rep_distance). For 4 notes, 3 transitions per chord → significant length overhead. |
| Lane width | No change (single lane). |

### Acoustic Implications
| Aspect | Analysis |
|--------|----------|
| Tire-groove physics | 2024 FEM study shows tire response rolls off above ~10 Hz modulation. Arpeggiation at 4 notes × 10 Hz = 40 Hz chord rate — **likely audible as distinct notes, not fused chord**. |
| Temporal smearing | Tire contact patch (~200 mm) spans multiple grooves. Rapid note changes smear together. |
| Harmonicity | If notes are harmonically related (e.g., major triad), missing fundamental may help fusion. But inharmonic chords (clusters) will not fuse. |
| Speed dependency | Perceived arpeggio rate = vehicle speed / chord_length. At 40 km/h vs 60 km/h, rate differs 1.5× — **perception changes with speed**. |

### Constraint Implications
| Constraint | Impact |
|------------|--------|
| HC01 (speed range) | Unchanged |
| HC04 (repetition_distance_min) | **Major risk**: individual note spacing must still ≥30 mm. High notes in chord may violate. |
| SC01 (tight_tolerance) | More segments → more warnings |
| SC03 (large_interval) | Now applies within arpeggio sequence — large jumps between chord tones trigger warnings |
| **New constraints needed** | Max arpeggio rate (notes/sec), max chord density (grooves/m), chord transition smoothness |

### Implementation Implications
| Area | Changes Required |
|------|------------------|
| `MusicalEvent` | Add `chord_group_id` or `arpeggio_order` field |
| `Melody` | Becomes sequence of "chord events" each containing multiple notes |
| `compile_layout` | Generate grooves for each note in chord sequentially with micro-transitions |
| `optimizer` | Must optimize chord as unit (octave shift all voices together) |
| `project.json` | Single geometry_hash still works (one lane) |
| Transcription | Must detect chords and assign arpeggio order |

### Feasibility Verdict
**Conditionally feasible for low-frequency, harmonically simple chords (Tier 1 homophonic). Fails for high-frequency or inharmonic content.** Requires strict limits: max 3 notes, fundamental < 500 Hz, harmonic series only.

---

## Approach B: Perceptual Reduction (Single-Note Proxy for Chord)

### Concept
Replace each chord with a single "representative" note that maximizes perceptual similarity to the chord. Options: root note, missing fundamental, spectral centroid, or psychoacoustically optimized single pitch.

### Mechanical Implications
| Aspect | Analysis |
|--------|----------|
| Groove density | **No increase** — same as monophonic. One groove pattern per time slice. |
| Pavement integrity | Unchanged from v1.0 — all existing HC04 guarantees hold. |
| Transition zones | Unchanged — one transition per chord change. |
| Lane width | No change. |

### Acoustic Implications
| Aspect | Analysis |
|--------|----------|
| Perceptual fidelity | **Fundamental limitation**: A single sine wave cannot replicate a chord's timbre. Missing fundamental only works for harmonic series with sufficient harmonics present. Real tire-groove sound has limited harmonics (2024 FEM: weak above 3rd harmonic). |
| Chord quality lost | Major vs minor vs diminished — all map to same root note. Inversions lost. Extensions (7th, 9th) lost. |
| Speed invariance | Single note perception is speed-invariant (unlike arpeggiation). |

### Constraint Implications
| Constraint | Impact |
|------------|--------|
| All existing constraints | Unchanged — same checking logic applies |
| **New constraints needed** | Perceptual fidelity metric (e.g., "chord reduction error" — not yet defined) |

### Implementation Implications
| Area | Changes Required |
|------|------------------|
| `MusicalEvent` | Add `original_chord` field (list of pitches) for provenance; `pitch_hz` becomes the reduced pitch |
| `Melody` | Same structure — events carry chord metadata |
| `compile_layout` | Unchanged — compiles the reduced pitch |
| `optimizer` | Unchanged — optimizes reduced melody |
| `project.json` | Store original chord in event metadata for audit trail |
| Transcription | Must detect chords and choose reduction strategy |

### Feasibility Verdict
**Technically simplest, but musically impoverished.** Acceptable only for "melody + bass" where bass is the reduction target. Fails for any music where harmony carries meaning (hymns, chorales, jazz). Not recommended as primary approach.

---

## Approach C: Multi-Lane (Spatial Separation of Voices)

### Concept
Assign each voice to a separate physical lane. Lane 1 = soprano, Lane 2 = alto, Lane 3 = tenor, Lane 4 = bass. Vehicle straddles lanes or multiple vehicles (one per lane) play simultaneously.

### Mechanical Implications
| Aspect | Analysis |
|--------|----------|
| Groove density per lane | Unchanged from monophonic — each lane carries one voice. |
| Pavement integrity | Per-lane integrity preserved. **But**: total road width increases 4×. Drainage, subgrade, lane marking, edge support all multiply. |
| Transition zones | Per-lane transitions. **Synchronization challenge**: all lanes must align chord changes at same chainage. |
| Lane width | Standard lane 3.5 m × 4 = 14 m + shoulders. **Major civil works**. |

### Acoustic Implications
| Aspect | Analysis |
|--------|----------|
| Perceptual fidelity | **Highest fidelity**: each voice is physically independent, full bandwidth, no temporal smearing. Driver hears true polyphony (if straddling) or ensemble (if multiple vehicles). |
| Vehicle straddling | Single vehicle with tires in multiple lanes — tire 1 hears soprano, tire 2 hears alto. Requires precise lane positioning. |
| Multi-vehicle | Convoy of vehicles, one per lane — true ensemble. Coordination required. |
| Cross-lane interference | Groove vibration may couple through pavement — needs FEM study. |

### Constraint Implications
| Constraint | Impact |
|------------|--------|
| HC01–HC05 | Applied per-lane (independent) |
| **New constraints needed** | Cross-lane synchronization (chainage alignment), lane-to-lane phase coherence, maximum total width, drainage/slope per lane |

### Implementation Implications
| Area | Changes Required |
|------|------------------|
| `MusicalEvent` | Add `lane_id` (1–N) |
| `Melody` | Becomes `Score` with `lanes: list[Melody]` |
| `compile_layout` | Compile each lane independently → `LayoutPerLane` |
| `optimizer` | Optimize per-lane, then verify synchronization |
| `project.json` | Multiple `geometry_hash` (one per lane) or combined hash |
| Export | SVG must show all lanes; CSV per lane |
| FEM export | Per-lane packets + cross-lane coupling model |

### Feasibility Verdict
**Highest acoustic fidelity, highest civil cost.** Only viable for dedicated test tracks or new-construction roads with 4+ lanes. Not retrofit-friendly. Requires multi-vehicle or precise straddling — operational complexity high.

---

## Approach D: Perceptual Optimization (Psychoacoustically Designed Groove Patterns)

### Concept
Design a **single groove pattern per chord** that directly excites the auditory system to perceive the target chord. Instead of playing notes sequentially (A) or reducing to one note (B), engineer the groove spacing/width/depth sequence to produce a vibration spectrum matching the chord's harmonic structure.

### Mechanical Implications
| Aspect | Analysis |
|--------|----------|
| Groove density | Variable — optimized pattern may use non-uniform spacing, variable width/depth. Could be denser or sparser than arpeggiation. |
| Pavement integrity | **Unknown** — non-periodic patterns not covered by 2024 FEM study (which assumes periodic grooves). New FEM needed. |
| Transition zones | Chord-to-chord transitions become pattern morphing — complex. |
| Lane width | Single lane. |

### Acoustic Implications
| Aspect | Analysis |
|--------|----------|
| Theoretical basis | Tire vibration spectrum depends on groove spacing spectrum (Fourier relationship). A chord = multiple frequencies. Can we design a groove sequence whose Fourier transform has peaks at chord frequencies? |
| Literature gap | No published work on "chord grooves." 2024 FEM study only covers single-frequency periodic grooves. |
| Feasibility | **Speculative**. Inverse problem: given target spectrum, find groove sequence. Ill-posed — many solutions, but constrained by HC04 (min spacing), manufacturing (min feature size), tire physics (contact patch filtering). |
| Speed dependency | Groove pattern is fixed in space. Frequency content scales with speed (f = v/λ). **Chord intervals preserved** (ratios constant), but absolute pitch shifts with speed — same as monophonic. |

### Constraint Implications
| Constraint | Impact |
|------------|--------|
| HC04 (repetition_distance_min) | Must apply to **local** spacing (min distance between any two groove edges) |
| **New constraints needed** | Spectral fidelity metric, max groove density variation, pattern manufacturability (CNC milling limits), transition spectral continuity |

### Implementation Implications
| Area | Changes Required |
|------|------------------|
| `MusicalEvent` | Replace `pitch_hz` with `target_spectrum` or `chord_pitches_hz` |
| `compile_layout` | **Complete rewrite** — new physics solver (inverse spectral design) |
| `optimizer` | Spectral optimization (gradient-based or evolutionary) |
| `project.json` | Store target spectrum + groove pattern hash |
| Validation | New validation: spectral comparison (measured vs target) |
| FEM | Full transient simulation per chord pattern |

### Feasibility Verdict
**Research project, not engineering.** Requires:
- New tire-groove physics model (beyond f = v/(s+w))
- Experimental validation (no literature)
- Manufacturing process development
- **Not viable for M9 implementation timeline.** Could be M12+ research track.

---

## Comparative Summary

| Dimension | A: Arpeggiation | B: Perceptual Reduction | C: Multi-Lane | D: Perceptual Optimization |
|-----------|-----------------|------------------------|---------------|----------------------------|
| **Acoustic fidelity** | Low–Medium (speed-dependent) | Low (timbre lost) | **High** | Unknown (theoretical) |
| **Mechanical risk** | Medium (density limits) | **Low** (same as v1) | High (civil works) | High (unproven patterns) |
| **Implementation effort** | Medium (schema + compiler) | **Low** (metadata only) | High (multi-lane infra) | Very High (new physics) |
| **Constraint compatibility** | Medium (new constraints) | **High** (reuse v1) | Low (new constraint types) | Very Low (new physics) |
| **Tier support** | Tier 1 only | Tier 1 only | **All tiers** | All tiers (theoretically) |
| **Retrofit feasible** | Yes | Yes | **No** | Yes |
| **Speed invariance** | No | Yes | Yes | Yes (intervals) |
| **M9 readiness** | **Yes** (with limits) | **Yes** (but poor UX) | No | No |

---

## Evidence from Investigation Tasks (I1–I6)

*To be populated after I1–I6 completion. Placeholders:*

- **I1 (Literature review)**: [pending]
- **I2 (FEM study applicability)**: [pending]
- **I3 (Perceptual thresholds)**: [pending]
- **I4 (Manufacturing limits)**: [pending]
- **I5 (Schema migration prototyping)**: [pending]
- **I6 (Constraint gap analysis)**: [pending]

---

**End of Candidate Approaches Analysis.** This document feeds directly into the Decision Record (03-decision-record.md).