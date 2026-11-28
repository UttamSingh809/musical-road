# Error Catalog

**Theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.**

Complete reference of all typed errors in the Audio-to-Musical-Road system, with exit codes, structured arguments, and remedies.

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Typed error (MusicalRoadError subclass) |
| 2 | Unexpected bug (unhandled exception) |
| 3 | Reserved |
| 4 | Doctor environment failure (DoctorError) |

## Error Classes

### UnitMismatchError
**Exit code:** 1

Raised when a quantity has an unexpected unit.

**Structured args:**
- `quantity` (str): Name of the quantity
- `expected_unit` (str): Expected unit suffix
- `got_unit` (str): Actual unit suffix

**Remedy:**
> Convert {quantity} to {expected_unit} before passing to the function. Check that unit suffixes (_m, _s, _hz, _kg) are used correctly.

**Example:**
```python
raise UnitMismatchError("speed", "m/s", "km/h")
```

---

### InfeasibleFrequencyError
**Exit code:** 1

Raised when target frequency requires non-positive spacing (s ≤ 0).

**Structured args:**
- `frequency_hz` (float): Target frequency
- `speed_m_s` (float): Vehicle speed
- `width_m` (float): Groove width
- `required_spacing_m` (float): Computed spacing (≤ 0)

**Remedy:**
> Increase vehicle speed (currently {speed_m_s:.2f} m/s) or decrease groove width (currently {width_m:.6f} m) so that speed/frequency > width. Required spacing: {required_spacing_m:.6f} m.

**Example:**
```python
raise InfeasibleFrequencyError(frequency_hz=1000.0, speed_m_s=10.0, width_m=0.005)
```

---

### NoteTooShortError
**Exit code:** 1

Raised when a note contains zero complete grooves (length < repetition distance).

**Structured args:**
- `note_id` (str): Event identifier
- `duration_s` (float): Note duration
- `length_m` (float): Physical length at speed
- `repetition_distance_m` (float): Distance for one cycle

**Remedy:**
> Lengthen note {note_id} (currently {duration_s:.3f} s) or increase vehicle speed so that the note length ({length_m:.6f} m) exceeds the repetition distance ({repetition_distance_m:.6f} m).

**Example:**
```python
raise NoteTooShortError("note1", 0.1, 0.5, 1.0)
```

---

### BudgetExceededError
**Exit code:** 1

Raised when total chainage exceeds the road length budget.

**Structured args:**
- `required_m` (float): Required length
- `budget_m` (float): Budget length
- `excess_m` (float): Amount over budget

**Remedy:**
> Reduce required length ({required_m:.3f} m) to fit within budget ({budget_m:.3f} m). Options: apply octave shift, compress durations, drop notes, or change target speed.

**Example:**
```python
raise BudgetExceededError(required_m=150.0, budget_m=100.0)
```

---

### ConstraintViolationError
**Exit code:** 1

Raised when a hard constraint is violated.

**Structured args:**
- `rule_name` (str): Constraint rule name
- `offending_value` (float): Actual value
- `limit` (float): Constraint limit

**Remedy:**
> Adjust melody or design parameters so that {rule_name} ({offending_value:.6f}) does not exceed the limit ({limit:.6f}).

**Example:**
```python
raise ConstraintViolationError("max_repetition_distance", 15.0, 10.0)
```

---

### TranscriptionConfidenceError
**Exit code:** 1

Raised when transcription confidence is below threshold.

**Structured args:**
- `event_id` (str): Event identifier
- `confidence` (float): Actual confidence [0,1]
- `threshold` (float): Required threshold [0,1]

**Remedy:**
> Review transcription for event {event_id} (confidence {confidence:.3f}). Consider re-transcribing with better audio quality or manually correcting the pitch/duration.

**Example:**
```python
raise TranscriptionConfidenceError("event_5", 0.45, 0.8)
```

---

### ReproducibilityError
**Exit code:** 1

Raised when a reproduction check fails (hash mismatch).

**Structured args:**
- `what` (str): What failed (e.g., "chainage.csv", "project.json")
- `expected_hash` (str): Expected SHA256
- `got_hash` (str): Actual SHA256

**Remedy:**
> Re-run the exact same command with the same inputs. Ensure no files have been modified. The {what} hash changed from {expected_hash[:12]} to {got_hash[:12]}.

**Example:**
```python
raise ReproducibilityError("chainage.csv", "abc123...", "def456...")
```

---

### MissingFileError
**Exit code:** 1

Raised when a required file for reproduction is missing.

**Structured args:**
- `path` (str): Missing file path

**Remedy:**
> Restore the missing file at {path} or update the project.json to reference the correct location.

**Example:**
```python
raise MissingFileError(Path("output/chainage.csv"))
```

---

### UnresolvableError
**Exit code:** 1

Raised when the optimizer cannot proceed due to malformed inputs.

**Structured args:**
- `reason` (str): Description of the issue

**Remedy:**
> Fix the input issue: {reason}. Check that melody, design parameters, and calibration are well-formed.

**Example:**
```python
raise UnresolvableError("melody has no events")
```

---

### DoctorError
**Exit code:** 4

Raised when `road doctor` detects environment problems.

**Structured args:**
- `check_name` (str): Name of the failed check
- `message` (str): Failure description

**Remedy:**
> Fix the environment issue reported by the '{check_name}' check. Run 'road doctor --verbose' for details.

**Example:**
```python
raise DoctorError("python_version", "Python 3.10 found, need 3.11+")
```

---

### UnknownEstimatorError
**Exit code:** 1

Raised when an unknown pitch estimator is requested.

**Structured args:**
- `estimator_name` (str): Requested estimator name
- `available` (list[str]): List of available estimators

**Remedy:**
> Use one of the available estimators: {available}. '{estimator_name}' is not recognized.

**Example:**
```python
raise UnknownEstimatorError("crepe", ["pyin", "pm"])
```

## Error Formatting

All errors support structured formatting via `cli_format.py`:

```python
from audio_musical_road.cli_format import format_error, print_error

# Pretty print with remedy
print(format_error(err))

# Print to stderr and get exit code
exit_code = print_error(err)
```

## Best Practices

1. **Always catch typed errors** — Use specific exception classes
2. **Check structured_args** — For programmatic error handling
3. **Display remedy to users** — Every error includes actionable guidance
4. **Exit codes are stable** — 1=typed, 2=bug, 4=doctor
5. **Never raise bare Exception** — Use MusicalRoadError subclasses