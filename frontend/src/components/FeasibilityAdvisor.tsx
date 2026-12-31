import { useEffect, useState } from "react";

import { api } from "../api";
import { formatHzWithNote } from "../lib/notes";
import type { AdvisorResponse, CandidateMelody } from "../types";
import { Badge, Metric, Notice } from "../ui";

interface FeasibilityAdvisorProps {
  melody: CandidateMelody;
  runId: string | null;
  speedKmh: number;
  transposeBusy: boolean;
  onApplyTranspose: (semitones: number) => Promise<void>;
}

export function FeasibilityAdvisor({
  melody,
  runId,
  speedKmh,
  transposeBusy,
  onApplyTranspose,
}: FeasibilityAdvisorProps) {
  const [report, setReport] = useState<AdvisorResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const suggestedShift = report?.suggested_semitone_shift ?? null;

  useEffect(() => {
    let cancelled = false;
    setReport(null);
    setError(null);
    const timeout = window.setTimeout(() => {
      setLoading(true);
      const request = runId === null
        ? api.advise({ melody, speed_kmh: speedKmh })
        : api.advise({ run_id: runId, speed_kmh: speedKmh });
      void request
        .then((result) => {
          if (!cancelled) setReport(result);
        })
        .catch((reason: unknown) => {
          if (!cancelled) {
            setError(reason instanceof Error ? reason.message : "Could not analyze feasibility.");
          }
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    }, 250);
    return () => {
      cancelled = true;
      window.clearTimeout(timeout);
    };
  }, [melody, runId, speedKmh]);

  return (
    <section className="panel feasibility-advisor" aria-label="Feasibility Advisor">
      <div className="panel-heading">
        <h3>Feasibility Advisor</h3>
        {report !== null && (
          <Badge tone={report.feasible ? "ok" : "amber"}>
            {report.feasible ? "FEASIBLE" : "REVIEW"}
          </Badge>
        )}
      </div>
      <p className="panel-intro">
        Read-only repetition-distance analysis using the declared speed of {speedKmh} km/h.
      </p>
      {loading && <p role="status">Checking feasibility…</p>}
      {error !== null && (
        <Notice tone="danger" title="Feasibility check failed">
          <p>{error}</p>
        </Notice>
      )}
      {report !== null && (
        <>
          <div className="metric-grid">
            <Metric label="Maximum pitch" value={formatHzWithNote(report.max_pitch_hz)} />
            <Metric
              label="Minimum repetition distance"
              value={`${report.min_repetition_distance_mm.toFixed(2)} mm`}
            />
            {report.suggested_speed_kmh !== null && (
              <Metric
                label="Minimum feasible speed"
                value={`${report.suggested_speed_kmh.toFixed(1)} km/h`}
              />
            )}
          </div>
          {report.speed_violation !== null && (
            <Notice tone="warning" title="Speed outside allowed range">
              <p>{report.speed_violation}</p>
            </Notice>
          )}
          <ul className="plain-list advisor-notes">
            {report.notes.map((note) => (
              <li key={note.event_id}>
                <Badge
                  tone={
                    note.status === "ok"
                      ? "ok"
                      : note.status === "warning"
                        ? "amber"
                        : "danger"
                  }
                >
                  {note.status}
                </Badge>
                {" — "}
                {formatHzWithNote(note.pitch_hz)}, {note.repetition_distance_mm.toFixed(2)} mm
              </li>
            ))}
          </ul>
          {suggestedShift !== null && (
            <button
              type="button"
              className="secondary"
              disabled={transposeBusy}
              onClick={() => void onApplyTranspose(suggestedShift)}
            >
              {transposeBusy
                ? "Transposing…"
                : `Apply Suggested Transpose (${suggestedShift} semitones)`}
            </button>
          )}
        </>
      )}
    </section>
  );
}
