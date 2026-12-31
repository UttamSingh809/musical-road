import { ListPlus, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";

import { FeasibilityAdvisor } from "./FeasibilityAdvisor";
import type { CandidateEvent, CandidateMelody } from "../types";
import { formatHzWithNote } from "../lib/notes";
import { Notice } from "../ui";
import { PianoRoll } from "./PianoRoll";

interface ManualMelodyProps {
  melody: CandidateMelody | null;
  speedKmh: number;
  onChange: (melody: CandidateMelody) => void;
}

function makeEvent(
  index: number,
  pitchHz: number,
  startTimeS: number,
  durationS = 0.5,
): CandidateEvent {
  return {
    id: `manual_${index + 1}`,
    source: "manual",
    pitch_hz: pitchHz,
    midi_note: null,
    start_time_s: startTimeS,
    duration_s: durationS,
    confidence: 1,
    voicing_flag: true,
    edited_by_user: true,
  };
}

function emptyMelody(events: CandidateEvent[]): CandidateMelody {
  return {
    schema_version: "1.0",
    melody_id: "manual_melody",
    source: "manual",
    events,
    preprocessing_log: [],
  };
}

export function ManualMelody({ melody, speedKmh, onChange }: ManualMelodyProps) {
  const [paste, setPaste] = useState("");
  const [pasteError, setPasteError] = useState<string | null>(null);
  const events = melody?.events ?? [];

  const updateEvents = (next: CandidateEvent[]) => onChange(emptyMelody(next));

  const updateEvent = (index: number, field: "pitch_hz" | "start_time_s" | "duration_s", value: number) => {
    const next = events.map((event, eventIndex) =>
      eventIndex === index
        ? { ...event, [field]: value, ...(field === "pitch_hz" ? { midi_note: null } : {}) }
        : event,
    );
    updateEvents(next);
  };

  const transposeEvent = (index: number, semitones: number) => {
    updateEvents(events.map((event, eventIndex) =>
      eventIndex === index
        ? { ...event, pitch_hz: event.pitch_hz * 2 ** (semitones / 12), midi_note: null }
        : event,
    ));
  };

  const transposeMelody = async (semitones: number) => {
    updateEvents(events.map((event) => ({
      ...event,
      pitch_hz: event.pitch_hz * 2 ** (semitones / 12),
      midi_note: null,
    })));
  };

  const loadPreset = () => {
    const preset = [
      makeEvent(0, 392, 0),
      makeEvent(1, 440, 0.5),
      makeEvent(2, 493.88, 1),
      makeEvent(3, 523.25, 1.5),
    ];
    updateEvents(preset);
  };

  const addRow = () => {
    const previousEnd = events.length === 0
      ? 0
      : Math.max(...events.map((event) => event.start_time_s + event.duration_s));
    updateEvents([...events, makeEvent(events.length, 440, previousEnd)]);
  };

  const removeRow = (index: number) => {
    updateEvents(events.filter((_, eventIndex) => eventIndex !== index).map((event, eventIndex) => ({
      ...event,
      id: `manual_${eventIndex + 1}`,
    })));
  };

  const handlePaste = (event: FormEvent) => {
    event.preventDefault();
    try {
      const parsed = JSON.parse(paste) as {
        melody_id?: string;
        source?: string;
        events?: Array<Record<string, unknown>>;
      };
      if (parsed.source !== "manual" || !Array.isArray(parsed.events) || parsed.events.length === 0) {
        throw new Error("JSON must have source \"manual\" and a non-empty events array.");
      }
      const next = parsed.events.map((item, index) => {
        const pitch_hz = Number(item.pitch_hz);
        const start_time_s = Number(item.start_time_s);
        const duration_s = Number(item.duration_s);
        if (!Number.isFinite(pitch_hz) || pitch_hz <= 0 ||
            !Number.isFinite(start_time_s) || start_time_s < 0 ||
            !Number.isFinite(duration_s) || duration_s < 0.05) {
          throw new Error(`Event ${index + 1} has invalid pitch or timing fields.`);
        }
        return makeEvent(index, pitch_hz, start_time_s, duration_s);
      });
      onChange({
        schema_version: "1.0",
        melody_id: typeof parsed.melody_id === "string" ? parsed.melody_id : "manual_melody",
        source: "manual",
        events: next,
        preprocessing_log: [],
      });
      setPasteError(null);
    } catch (error) {
      setPasteError(error instanceof Error ? error.message : "Could not parse melody JSON.");
    }
  };

  return (
    <div className="stack">
      <div className="panel">
        <div className="panel-heading">
          <h3>Manual notes</h3>
          <button type="button" className="secondary compact-button" onClick={loadPreset}>
            Load G4-A4-B4-C5 Test Scale
          </button>
        </div>

        {events.length > 0 && <PianoRoll events={events} speedKmh={speedKmh} />}

        {events.length === 0 ? (
          <Notice tone="info" title="No manual notes yet">
            <p>Load the test scale or add a row to begin.</p>
          </Notice>
        ) : (
          <div className="table-wrap manual-table-wrap">
            <table className="data-table manual-table">
              <thead>
                <tr>
                  <th scope="col">Index</th>
                  <th scope="col">Pitch (Hz) · Note</th>
                  <th scope="col">Start (s)</th>
                  <th scope="col">Duration (s)</th>
                  <th scope="col"><span className="visually-hidden">Remove</span></th>
                </tr>
              </thead>
              <tbody>
                {events.map((event, index) => (
                  <tr key={event.id}>
                    <td className="mono">{index + 1}</td>
                    <td>
                      <div className="manual-pitch-control">
                        <input
                          aria-label={`Pitch Hz row ${index + 1}`}
                          type="number"
                          min={50}
                          max={1200}
                          step={0.01}
                          value={event.pitch_hz}
                          onChange={(change) => updateEvent(index, "pitch_hz", Number(change.currentTarget.value))}
                        />
                        <span className="manual-pitch-label mono">
                          {formatHzWithNote(event.pitch_hz)}
                        </span>
                        <div className="manual-pitch-buttons">
                          <button
                            type="button"
                            className="icon-button"
                            aria-label={`Lower row ${index + 1} by one semitone`}
                            onClick={() => transposeEvent(index, -1)}
                          >
                            −1
                          </button>
                          <button
                            type="button"
                            className="icon-button"
                            aria-label={`Raise row ${index + 1} by one semitone`}
                            onClick={() => transposeEvent(index, 1)}
                          >
                            +1
                          </button>
                        </div>
                      </div>
                    </td>
                    <td>
                      <input
                        aria-label={`Start seconds row ${index + 1}`}
                        type="number"
                        min={0}
                        step={0.01}
                        value={event.start_time_s}
                        onChange={(change) => updateEvent(index, "start_time_s", Number(change.currentTarget.value))}
                      />
                    </td>
                    <td>
                      <input
                        aria-label={`Duration seconds row ${index + 1}`}
                        type="number"
                        min={0.05}
                        step={0.01}
                        value={event.duration_s}
                        onChange={(change) => updateEvent(index, "duration_s", Number(change.currentTarget.value))}
                      />
                    </td>
                    <td>
                      <button
                        type="button"
                        className="icon-button"
                        onClick={() => removeRow(index)}
                        aria-label={`Remove row ${index + 1}`}
                      >
                        <Trash2 size={15} aria-hidden="true" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <button type="button" className="secondary" onClick={addRow}>
          <ListPlus size={16} aria-hidden="true" /> Add Row
        </button>
      </div>

      {melody !== null && events.length > 0 && (
        <FeasibilityAdvisor
          melody={melody}
          runId={null}
          speedKmh={speedKmh}
          transposeBusy={false}
          onApplyTranspose={transposeMelody}
        />
      )}

      <details className="panel">
        <summary>Paste Melody JSON</summary>
        <form onSubmit={handlePaste} className="stack paste-form">
          <label className="field">
            <span className="field-label">Melody JSON</span>
            <textarea
              value={paste}
              onChange={(change) => setPaste(change.currentTarget.value)}
              rows={8}
              placeholder={'{"melody_id":"manual","source":"manual","events":[...]}'}
            />
          </label>
          {pasteError !== null && (
            <Notice tone="danger" title="JSON validation failed">
              <p>{pasteError}</p>
            </Notice>
          )}
          <button type="submit" className="secondary">Validate & Populate</button>
        </form>
      </details>
    </div>
  );
}
