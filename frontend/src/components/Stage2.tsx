import { ClipboardCheck, Fingerprint, PenLine } from "lucide-react";
import { useState, type FormEvent } from "react";

import type { ApiFailure, CandidateMelody, ConfirmResponse } from "../types";
import { formatTimestamp, truncateHash } from "../utils";
import { Badge, CopyButton, EmptyState, LockedPanel, Notice, Stage } from "../ui";

interface Stage2Props {
  runId: string | null;
  candidate: CandidateMelody | null;
  confirmed: ConfirmResponse | null;
  busy: boolean;
  failure: ApiFailure | null;
  onConfirm: (input: {
    runId: string;
    confirmer: string;
    reviewSummary: string;
  }) => Promise<void>;
}

export function Stage2({
  runId,
  candidate,
  confirmed,
  busy,
  failure,
  onConfirm,
}: Stage2Props) {
  const [confirmer, setConfirmer] = useState("");
  const [reviewSummary, setReviewSummary] = useState("");
  const [clientError, setClientError] = useState<string | null>(null);

  const locked = candidate === null || runId === null;
  const canSubmit = !locked && !busy && confirmer.trim() !== "" && reviewSummary.trim() !== "";

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (locked || runId === null) {
      setClientError("Transcribe an audio file before confirming a candidate.");
      return;
    }
    if (confirmer.trim() === "") {
      setClientError("Reviewer name is required.");
      return;
    }
    if (reviewSummary.trim() === "") {
      setClientError("Review summary is required.");
      return;
    }
    setClientError(null);
    void onConfirm({ runId, confirmer, reviewSummary });
  };

  const stageBadge = confirmed ? (
    <Badge tone="ok">CONFIRMED</Badge>
  ) : candidate !== null ? (
    <Badge tone="amber">AWAITING REVIEW</Badge>
  ) : (
    <Badge tone="muted">LOCKED</Badge>
  );

  return (
    <Stage
      number={2}
      title="Human Confirmation Gate"
      subtitle="A named reviewer attests to the candidate hash. Compilation stays blocked until this gate passes."
      badge={stageBadge}
    >
      {locked ? (
        <LockedPanel>
          Transcribe an audio file in Stage 1 to produce a candidate. This gate is unavailable
          until then.
        </LockedPanel>
      ) : (
        <div className="grid grid-two">
          <div className="stack">
            <form className="panel" onSubmit={handleSubmit}>
              <div className="panel-heading">
                <h3>Attestation</h3>
                <PenLine size={18} aria-hidden="true" />
              </div>

              <label className="field">
                <span className="field-label">Reviewer Name (--as)</span>
                <input
                  type="text"
                  value={confirmer}
                  onChange={(event) => setConfirmer(event.currentTarget.value)}
                  placeholder="e.g. A. Reviewer"
                  autoComplete="name"
                />
              </label>

              <label className="field">
                <span className="field-label">Review Summary (--note)</span>
                <textarea
                  value={reviewSummary}
                  onChange={(event) => setReviewSummary(event.currentTarget.value)}
                  placeholder="What was reviewed, and by what criteria?"
                  rows={4}
                />
              </label>

              <button type="submit" className="primary" disabled={!canSubmit}>
                {busy ? (
                  <>
                    <span className="button-spinner" aria-hidden="true" /> Recording confirmation…
                  </>
                ) : (
                  <>
                    <ClipboardCheck size={16} aria-hidden="true" /> Confirm Candidate Melody
                  </>
                )}
              </button>

              {clientError !== null && (
                <Notice tone="warning" title="Local input check">
                  <p>{clientError}</p>
                </Notice>
              )}
              {failure !== null && <InlineFailure failure={failure} />}

              <p className="hint">
                This endpoint records a confirmation for the candidate exactly as transcribed;
                it does not apply edits. The gate is mandatory for any compiled proposal.
              </p>
            </form>

            <Notice tone="info" title="Why the gate exists">
              <p>
                Transcription output is never committed to the geometry pipeline without an
                explicit human confirmation record. The API returns HTTP 400 for an empty
                confirmer or review summary and HTTP 409 when no candidate exists.
              </p>
            </Notice>
          </div>

          <div className="stack">
            {confirmed !== null ? (
              <ConfirmationPanel confirmed={confirmed} />
            ) : (
              <div className="panel">
                <div className="panel-heading">
                  <h3>Awaiting review</h3>
                  <Badge tone="amber">UNCONFIRMED</Badge>
                </div>
                <p className="panel-intro">
                  <Fingerprint size={16} aria-hidden="true" /> Candidate{" "}
                  <span className="mono">{candidate.melody_id}</span> holds{" "}
                  {candidate.events.length} event{candidate.events.length === 1 ? "" : "s"}.
                </p>
                <EmptyState title="No confirmation record yet">
                  <p>
                    Enter a reviewer name and review summary, then submit the attestation. The
                    candidate hash and melody hash are written to the run directory only on
                    success.
                  </p>
                </EmptyState>
              </div>
            )}
          </div>
        </div>
      )}
    </Stage>
  );
}

function ConfirmationPanel({ confirmed }: { confirmed: ConfirmResponse }) {
  return (
    <div className="panel">
      <div className="panel-heading">
        <h3>Confirmation recorded</h3>
        <Badge tone="ok">CONFIRMED</Badge>
      </div>

      <div className="hash-grid">
        <HashBlock label="candidate_hash" value={confirmed.candidate_hash} />
        <HashBlock label="melody_hash" value={confirmed.melody_hash} />
      </div>

      <dl className="definition-list">
        <div>
          <dt>Run</dt>
          <dd className="mono">{confirmed.run_id}</dd>
        </div>
        <div>
          <dt>Confirmed (UTC)</dt>
          <dd>{formatTimestamp(confirmed.confirmed_utc)}</dd>
        </div>
        <div>
          <dt>Confirmer</dt>
          <dd>{confirmed.confirmer}</dd>
        </div>
        <div>
          <dt>Review summary</dt>
          <dd>{confirmed.review_summary}</dd>
        </div>
      </dl>

      <Notice tone="ok" title="Gate passed">
        <p>
          The candidate has a valid confirmation record. Stage 3 remains blocked only if you
          change the candidate or start a new run.
        </p>
      </Notice>
    </div>
  );
}

function HashBlock({ label, value }: { label: string; value: string }) {
  return (
    <div className="hash-block">
      <div className="hash-block-head">
        <span className="hash-label">{label}</span>
        <span className="mono hash-full" title={value}>
          {truncateHash(value)}
        </span>
      </div>
      <CopyButton value={value} label="Copy hash" />
    </div>
  );
}

function InlineFailure({ failure }: { failure: ApiFailure }) {
  return (
    <Notice tone="danger" title={failure.status === 0 ? "Request failed" : `HTTP ${failure.status}`}>
      <p>{failure.message}</p>
    </Notice>
  );
}