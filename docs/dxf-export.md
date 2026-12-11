# DXF Export — Reviewer Guide

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

---

## 1. What this is

The DXF export (`road export --format dxf`) produces a **review medium** — a DXF file that a civil engineer can open in any CAD viewer, annotate, and **reject**. It is **not** a construction specification. It does not authorize, approve, or certify any public-road installation.

The DXF contains only:
- LINE entities for groove positions
- TEXT entities for the safety banner and reviewer metadata
- All entities on layers prefixed with `PROPOSAL`

The DXF does **not** contain:
- Dimensions, blocks, annotations, attributes
- Materials, tolerances, construction sequencing
- Quantities or bill of materials
- Any entity on a layer not prefixed with `PROPOSAL`

---

## 2. The Four Conditions (from SECURITY.md §2)

DXF export is **only** permitted when all four conditions hold:

1. **Mandatory PROPOSAL layer with safety banner**
   - Every entity is on a layer whose name begins with `PROPOSAL`
   - The `PROPOSAL` layer contains a TEXT entity with the full safety banner
   - There is no code path that writes an entity on a layer not prefixed by `PROPOSAL`
   - There is no CLI flag that suppresses the prefix

2. **Signed reviewer acknowledgment**
   - The caller must supply a `ReviewerAcknowledgment` JSON record containing:
     - `reviewer_name` (non-empty)
     - `reviewer_role` (non-empty; e.g., "civil engineer")
     - `acknowledged_utc` (ISO 8601)
     - `acknowledged_project_hash` (must equal the project's `project_hash`)
     - `acknowledged_banner` (must equal `safety.get_safety_banner()`)
   - The acknowledgment file is created as a separate step (`--acknowledgment <path>`)
   - If any field is missing or the project hash mismatches, `ConfirmationRequiredError` is raised

3. **Layout must reproduce before export**
   - `road export --format dxf` internally calls `reproduce()` with `strict=True`
   - If reproduce does not match, DXF is not written and `ReproducibilityError` is raised
   - This is the only acceptable failure mode for a stale project

4. **Explicit acknowledgment step**
   - The CLI does not accept `--format dxf` without `--acknowledgment`
   - If a user runs `road export project.json --format dxf` with no acknowledgment flag, the CLI exits 1 with a clear message directing them to this document and the acknowledgment template
   - It does NOT fall back to SVG or CSV
   - It does NOT silently prompt
   - `--yes-im-a-reviewer` is NOT a permitted flag

---

## 3. How to create an acknowledgment record

### 3.1 Generate a template

```bash
uv run python -c "
from pathlib import Path
from audio_musical_road.project.schema import ProjectFile
from audio_musical_road.project.acknowledgment import write_acknowledgment_template

project = ProjectFile.model_validate_json(
    Path('examples/reference_project/project.json').read_text())
write_acknowledgment_template(project, Path('acknowledgment.json'), overwrite=True)
"
```

This writes `acknowledgment.json` with the correct `acknowledged_project_hash` and `acknowledged_banner` pre-filled, and empty fields for the reviewer to complete.

### 3.2 Fill in the reviewer fields

Edit `acknowledgment.json` and provide:

```json
{
  "reviewer_name": "Jane Smith",
  "reviewer_role": "civil engineer",
  "acknowledged_utc": "2026-11-28T10:00:00Z",
  "acknowledged_project_hash": "97002a58eea18ccdc4b4c5bbfbe4f0bc72c79dead6cf794781db04679507c75f",
  "acknowledged_banner": "Theoretical proposal \u2014 not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review, authority approval, and controlled validation."
}
```

- `acknowledged_utc` must be ISO 8601 (UTC, with `Z` or `+00:00`)
- `acknowledged_project_hash` must exactly match the project's `project_hash` (64 lowercase hex chars)
- `acknowledged_banner` must exactly match the safety banner string (copy from the template)

### 3.3 Run the export

```bash
uv run road export examples/reference_project/project.json \
    --format dxf \
    --acknowledgment acknowledgment.json \
    --out output_dxf \
    --force
```

On success, the CLI prints:
```
exported output_dxf/layout.dxf (sha256 <hash>)
reviewer: Jane Smith (civil engineer)
```

---

## 4. What the DXF contains

### 4.1 Coordinate system
- Units: metres
- Origin: chainage 0, lane centreline at Y=0
- X axis: chainage (increasing)
- Y axis: lateral (positive = right, negative = left)
- Z axis: always 0

### 4.2 Layers
| Layer name | Purpose |
|------------|---------|
| `PROPOSAL` | Safety banner text, reviewer metadata text |
| `PROPOSAL_GROOVE_<segment_id>` | Groove LINE entities for each segment |
| `PROPOSAL_TRANSITION` | Transition boundary LINE entities |

Every layer name begins with `PROPOSAL` (case-sensitive).

### 4.3 Entity types
- **LINE**: Groove positions (from Y=-lane_half to Y=+lane_half at each chainage)
- **TEXT**: Safety banner on `PROPOSAL` layer; reviewer name/role/timestamp on `PROPOSAL` layer

No other entity types are written.

### 4.4 The PROPOSAL layer banner
The `PROPOSAL` layer contains a TEXT entity at (0, 0) with:
> Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review, authority approval, and controlled validation.

And a second TEXT entity at (0, -0.5) with:
> Reviewer: Jane Smith (civil engineer), acknowledged 2026-11-28T10:00:00Z

---

## 5. What the DXF does NOT contain

- Dimensions (no DIMENSION entities)
- Blocks (no INSERT, no BLOCK definitions)
- Annotations beyond the two TEXT entities on `PROPOSAL`
- Attributes (no ATTRIB entities)
- Materials, layers with materials, or rendering properties
- Tolerances or geometric dimensioning & tolerancing (GD&T)
- Construction sequencing or phasing
- Quantities, areas, volumes, or bill of materials
- Any entity on a layer not prefixed with `PROPOSAL`

---

## 6. How to review a DXF — five-step checklist

1. **Open in CAD viewer** — Verify the file opens without errors.
2. **Check the PROPOSAL layer** — Verify the safety banner text is present at (0, 0).
3. **Verify reviewer metadata** — Confirm the reviewer name, role, and timestamp match the acknowledgment record.
4. **Inspect groove geometry** — Grooves appear as LINE entities spanning the lane width at each chainage. Transitions appear as lines on `PROPOSAL_TRANSITION`.
5. **Confirm no unauthorized entities** — Run the verification script (Section 7) to ensure every entity is on a layer prefixed with `PROPOSAL` and no forbidden entity types exist.

---

## 7. What happens if you modify the DXF

The PROPOSAL layer banner **should be retained**. Removing it is a violation of the project's safety boundary. The software cannot prevent you from editing the DXF after export; the software can only label its output.

If you modify the DXF:
- The SHA-256 hash of the DXF will no longer match the export record
- The PROPOSAL layer banner may be removed — this violates the safety boundary
- The modified DXF must not be presented as an output of this software

---

## 8. Safety banner (verbatim)

> Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review, authority approval, and controlled validation.

---

## 9. Acknowledgment record JSON schema

```json
{
  "type": "object",
  "required": [
    "reviewer_name",
    "reviewer_role",
    "acknowledged_utc",
    "acknowledged_project_hash",
    "acknowledged_banner"
  ],
  "properties": {
    "reviewer_name": { "type": "string", "minLength": 1 },
    "reviewer_role": { "type": "string", "minLength": 1 },
    "acknowledged_utc": { "type": "string", "format": "date-time" },
    "acknowledged_project_hash": { "type": "string", "pattern": "^[0-9a-f]{64}$" },
    "acknowledged_banner": { "type": "string", "minLength": 1 }
  },
  "additionalProperties": false
}
```

---

**End of DXF Export Guide.**