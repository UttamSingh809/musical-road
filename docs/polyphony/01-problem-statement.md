# Problem Statement: Polyphonic Musical Roads

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

## 1. Why Polyphony Is Needed

The current v1.0 system (Milestone 7) supports only **monophonic** melodies: a single note at any given time. Real-world music—hymns, anthems, children's songs, folk tunes—is overwhelmingly polyphonic (multiple simultaneous voices). Users who want to encode a four-part chorale, a piano accompaniment with melody, or even a simple duet cannot do so with the current system.

Polyphony is the single most requested feature beyond v1.0 scope. Without it, the system remains a toy for single-line melodies rather than a tool for musical expression.

## 2. Why v1.0 Excludes Polyphony (Deliberate Design Decision)

Polyphony was explicitly **excluded from v1.0** for the following reasons:

### 2.1 Physics Model Limitation
The core equation `f = v / (s + w)` describes **one** frequency per vehicle trajectory. A single vehicle on a single lane hears one pitch at a time. Supporting multiple simultaneous pitches requires either:
- Multiple physical lanes (each with its own groove pattern)
- Temporal interleaving (arpeggiation) on a single lane
- Psychoacoustic fusion (perceptual reduction to a single perceived pitch)

None of these were solved in v1.0; the monophonic assumption is baked into the physics, geometry, and constraint layers.

### 2.2 Constraint System Designed for Monophonic Only
- HC04 (`repetition_distance_min`) checks per-segment spacing
- SC03 (`large_interval`) checks adjacent-note intervals
- Optimizer transforms (octave shift, duration compression, note drop) operate on a **single event sequence**
- No concept of "voice," "chord," or "simultaneous onset" exists in `MusicalEvent` or `Melody` schemas

### 2.3 Validation & Reproducibility Built for Single Track
- `project.json` stores one `geometry_hash` for one `chainage.csv`
- `road reproduce` checks one layout
- FEM export packets are per-segment, not per-voice

### 2.4 Scope Containment for v1.0 Stability
v1.0's goal: **one monophonic melody → one validated groove layout**. Adding polyphony would have:
- Doubled the schema surface area
- Required new constraint types (voice separation, chord spacing)
- Introduced non-determinism in voice assignment
- Blocked the v1.0 release by months

**Decision recorded in TASKS.md Milestone 7 "Hardening" — polyphony deferred to Milestone 8 (design study) and Milestone 9+ (implementation).**

## 3. What "Polyphony" Means in This Context

We define three tiers of polyphonic capability:

| Tier | Description | Example |
|------|-------------|---------|
| **Tier 1: Homophonic** | Melody + block chords (same rhythm, different pitches) | Hymn: soprano melody, alto/tenor/bass chords |
| **Tier 2: Contrapuntal** | Independent voices with different rhythms | Bach chorale: four independent lines |
| **Tier 3: Full Polyphonic** | Arbitrary simultaneous events, any rhythm, any pitch | Piano reduction, orchestral excerpt |

**v1.0 supports Tier 0 (monophonic) only.** M8 design study must decide which tier(s) M9+ should target.

## 4. Core Technical Challenges

### 4.1 Physical: One Vehicle, One Frequency at a Time
A tire traversing grooves produces **one** excitation frequency at any instant. Simultaneous pitches require:
- **Spatial separation**: Multiple lanes (C: multi-lane approach)
- **Temporal separation**: Rapid alternation (A: arpeggiation approach)
- **Perceptual fusion**: Brain merges rapid sequence into chord (B: perceptual reduction)
- **Optimized perceptual target**: Design groove pattern to maximize chord perception (D: perceptual optimization)

### 4.2 Mechanical: Groove Density vs. Pavement Integrity
- More grooves per meter → weaker pavement
- Multi-lane → wider road cross-section, drainage, lane marking
- Transition zones between chords become complex

### 4.3 Acoustic: Tire-Groove Interaction Is Not a Synthesizer
- Real tires don't cleanly "play" rapid arpeggios
- Groove edge radius, tire deformation, and surface compliance blur rapid transitions
- Literature shows >10 Hz modulation depth drops sharply (2024 FEM study)

### 4.4 Perceptual: Human Hearing Integrates Over ~50–100 ms
- Arpeggiation faster than ~10 notes/sec may fuse into chord
- But fusion depends on timbre, intensity, harmonicity — not guaranteed
- "Missing fundamental" effects may help or hurt

### 4.5 Constraint System Must Evolve
New constraints needed:
- Minimum voice separation (Hz or semitones)
- Maximum simultaneous groove density (grooves/m per lane)
- Chord transition smoothness
- Lane-to-lane synchronization (for multi-lane)

### 4.6 Schema Migration v1 → v2
- `MusicalEvent` needs `voice_id`, `chord_id`, or `simultaneous_group`
- `Melody` becomes `Score` with multiple voices
- `project.json` needs per-voice geometry hashes or combined hash strategy

## 5. Out of Scope for M8 Design Study

- Full implementation (M9+)
- Audio transcription of polyphonic input (requires source separation)
- Real-time playback or vehicle-in-the-loop testing
- CAD export formats (DXF/DWG) — still prohibited by SECURITY.md
- Regulatory approval pathway

## 6. Deliverables This Study Must Produce

Nine documents in `docs/polyphony/`:
1. **01-problem-statement.md** — this document
2. **02-candidate-approaches.md** — analysis of A/B/C/D
3. **03-decision-record.md** — ADR with PROPOSED status, chosen approach, rationale citing I1–I6
4. **04-schema-evolution.md** — v1→v2 migration strategy
5. **05-constraint-additions.md** — new constraints for chosen approach
6. **06-test-plan.md** — M9 test specification
7. **07-cost-and-risk.md** — engineering/mechanical/acoustic/perceptual/compatibility risks
8. **08-recommendation-summary.md** — one-page executive summary
9. **README.md** — entry point with safety banner

---

**End of Problem Statement.** This document establishes the baseline for the investigation tasks I1–I6 and the candidate approach analysis in 02-candidate-approaches.md.