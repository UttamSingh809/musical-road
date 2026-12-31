import { FileMusic, Hash } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";

import { playMelodyEvents, type PreviewStopHandle } from "../lib/audioPreview";
import { formatHzWithNote } from "../lib/notes";
import type { ApiFailure, CandidateMelody, Inspection } from "../types";
import { formatBytes, formatConfidence, formatSeconds, truncateHash } from "../utils";
import { Badge, EmptyState, Metric, Notice, Stage } from "../ui";
import { FeasibilityAdvisor } from "./FeasibilityAdvisor";
import { PianoRoll } from "./PianoRoll";

const ACCEPT = ".wav,.flac,.ogg,.oga,.mp3,.m4a,.aif,.aiff";

interface Stage1Props {
  runId: string | null;
  candidate: CandidateMelody | null;
  inspection: Inspection | null;
  speedKmh: number;
  busy: boolean;
  failure: ApiFailure | null;
  onTranscribe: (input: {
    file: File;
    estimator: string;
    hop_length: number;
    min_note_duration_s: number;
  }) => Promise<void>;
  onTranspose: (semitones: number) => Promise<void>;
}

export function Stage1({
  runId,
  candidate,
  inspection,
  speedKmh,
  busy,
  failure,
  onTranscribe,
  onTranspose,
}: Stage1Props) {
  const [file, setFile] = useState<File | null>(null);
  const [estimator, setEstimator] = useState("pyin");
  const [hopLength, setHopLength] = useState(512);
  const [minNoteDuration, setMinNoteDuration] = useState(0.08);
  const [clientError, setClientError] = useState<string | null>(null);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);

  useEffect(() => {
    if (file === null) {
      setAudioUrl(null);
      return;
    }
    const url = URL.createObjectURL(file);
    setAudioUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (file === null) {
      setClientError("Select an audio file first.");
      return;
    }
    if (hopLength <= 0) {
      setClientError("Hop length must be greater than zero.");
      return;
    }
    if (minNoteDuration <= 0) {
      setClientError("Minimum note duration must be greater than zero.");
      return;
    }
    setClientError(null);
    void onTranscribe({ file, estimator, hop_length: hopLength, min_note_duration_s: minNoteDuration });
  };

  const stageBadge = candidate ? (
    <Badge tone="amber">UNCONFIRMED CANDIDATE</Badge>
  ) : (
    <Badge tone="muted">AWAITING INPUT</Badge>
  );

  return (
    <Stage
      number={1}
      title="Ingest & Transcribe"
      subtitle="Upload audio and run the registered estimator. The result is an unconfirmed candidate."
      badge={stageBadge}
    >
      <div className="grid grid-two">
        <div className="stack">
          <form className="panel" onSubmit={handleSubmit}>
            <div className="panel-heading">
              <h3>Audio source</h3>
              <FileMusic size={18} aria-hidden="true" />
            </div>

            <label className="field">
              <span className="field-label">Audio file</span>
              <input
                type="file"
                accept={ACCEPT}
                onChange={(event) => {
                  setFile(event.currentTarget.files?.[0] ?? null);
                  setClientError(null);
                }}
              />
            </label>

            {file !== null && (
              <>
                <div className="file-line">
                  <span className="file-name">{file.name}</span>
                  <span className="mono muted">{formatBytes(file.size)}</span>
                </div>
                {audioUrl !== null && (
                  <audio className="native-audio" controls src={audioUrl} aria-label="Uploaded audio preview" />
                )}
              </>
            )}

            <div className="field-row field-row-three">
              <label className="field">
                <span className="field-label">Estimator</span>
                <select value={estimator} onChange={(event) => setEstimator(event.currentTarget.value)}>
                  <option value="pyin">pyin</option>
                </select>
              </label>
              <label className="field">
                <span className="field-label">Hop length</span>
                <input
                  type="number"
                  min={64}
                  step={64}
                  value={hopLength}
                  onChange={(event) => setHopLength(Number(event.currentTarget.value))}
                />
              </label>
              <label className="field">
                <span className="field-label">Min note duration (s)</span>
                <input
                  type="number"
                  min={0.01}
                  step={0.01}
                  value={minNoteDuration}
                  onChange={(event) => setMinNoteDuration(Number(event.currentTarget.value))}
                />
              </label>
            </div>

            <button type="submit" className="primary" disabled={busy || file === null}>
              {busy ? (
                <>
                  <span className="button-spinner" aria-hidden="true" /> Transcribing…
                </>
              ) : (
                <>Transcribe Audio</>
              )}
            </button>

            {clientError !== null && (
              <Notice tone="warning" title="Local input check">
                <p>{clientError}</p>
              </Notice>
            )}
            {failure !== null && <InlineFailure failure={failure} />}

            <p className="hint">
              Uploads are written only to the ephemeral run directory
              (<code>ROAD_WEB_RUN_DIR</code>). No audio is committed, and no confirmation or
              compile artifact is created by this step.
            </p>
          </form>

          <Notice tone="info" title="Deterministic boundary">
            <p>
              The candidate preserves confidence, voicing, source, and provenance metadata. The
              estimator does not decide human acceptance; Stage 2 does.
            </p>
          </Notice>
        </div>

        <div className="stack">
          {candidate !== null && inspection !== null ? (
            <CandidatePanel
              candidate={candidate}
              inspection={inspection}
              runId={runId}
              speedKmh={speedKmh}
              transposeBusy={busy}
              onTranspose={onTranspose}
            />
          ) : (
            <EmptyState title="No candidate yet">
              <p>
                Transcribe an audio file to populate the inspection summary and the read-only
                candidate note table.
              </p>
            </EmptyState>
          )}
        </div>
      </div>
    </Stage>
  );
}

function CandidatePanel({
  candidate,
  inspection,
  runId,
  speedKmh,
  transposeBusy,
  onTranspose,
}: {
  candidate: CandidateMelody;
  inspection: Inspection;
  runId: string | null;
  speedKmh: number;
  transposeBusy: boolean;
  onTranspose: (semitones: number) => Promise<void>;
}) {
  const events = candidate.events;
  const silenceCount = inspection.silence_ranges_s.length;
  const [candidatePlayback, setCandidatePlayback] = useState<PreviewStopHandle | null>(null);
  const [activeNoteIndex, setActiveNoteIndex] = useState<number | null>(null);
  const [candidatePlaybackError, setCandidatePlaybackError] = useState<string | null>(null);

  useEffect(() => () => candidatePlayback?.stop(), [candidatePlayback]);
  useEffect(() => {
    candidatePlayback?.stop();
    setCandidatePlayback(null);
    setActiveNoteIndex(null);
  }, [candidate.melody_id, candidate.events]);

  const handleCandidatePlayback = async () => {
    if (candidatePlayback !== null) {
      candidatePlayback.stop();
      setCandidatePlayback(null);
      setActiveNoteIndex(null);
      return;
    }
    const result = await playMelodyEvents(
      events.map((event) => ({
        pitch_hz: event.pitch_hz,
        start_time_s: event.start_time_s,
        duration_s: event.duration_s,
      })),
      {
        onNoteChange: setActiveNoteIndex,
        onPlaybackEnd: () => setCandidatePlayback(null),
      },
    );
    if (result.handle === undefined) {
      setCandidatePlaybackError(result.error);
      return;
    }
    setCandidatePlaybackError(null);
    setCandidatePlayback(result.handle);
  };

  return (
    <div className="stack">
      <FeasibilityAdvisor
        melody={candidate}
        runId={runId}
        speedKmh={speedKmh}
        transposeBusy={transposeBusy}
        onApplyTranspose={onTranspose}
      />
      <div className="panel">
        <div className="panel-heading">
          <h3>Inspection</h3>
          <Badge tone="amber">UNCONFIRMED CANDIDATE</Badge>
        </div>

        <div className="metric-grid">
          <Metric label="Duration" value={formatSeconds(inspection.duration_s)} />
          <Metric
            label="Sample rate"
            value={`${inspection.canonical_sample_rate_hz} Hz`}
            hint={`original ${inspection.original_sample_rate_hz} Hz`}
          />
          <Metric label="Channels" value={String(inspection.original_channels)} />
          <Metric
            label="Clipping"
            value={inspection.clipped ? "Yes" : "No"}
            hint={inspection.clipped ? "input exceeded full scale" : "no clipping detected"}
          />
          <Metric
            label="Silence ranges"
            value={String(silenceCount)}
            hint={silenceCount === 0 ? "none detected" : "rests may be silent frames"}
          />
          <Metric label="Unvoiced frames" value={String(inspection.unvoiced_frame_count)} />
          <Metric
            label="Short-note rejections"
            value={String(inspection.short_note_rejection_count)}
          />
          <Metric
            label="Estimator"
            value={inspection.estimator_name}
            hint={inspection.estimator_version}
          />
          <Metric
            label="Audio file"
            value={inspection.audio_file}
            mono
            hint="stored in the isolated run directory"
          />
          <Metric
            label="Audio SHA-256"
            value={truncateHash(inspection.sha256)}
            mono
            hint="source digest"
          />
        </div>

        {inspection.clipped && (
          <Notice tone="warning" title="Clipping warning">
            <p>
              The input contains samples at full scale. Review levels before treating the
              candidate as musically complete.
            </p>
          </Notice>
        )}
        {silenceCount > 0 && (
          <Notice tone="info" title="Silence ranges">
            <p>
              {silenceCount} silence range{silenceCount === 1 ? "" : "s"} were detected. Silent
              frames may represent rests; they are not silently discarded from the inspection.
            </p>
          </Notice>
        )}
        {inspection.warnings.length > 0 && (
          <Notice tone="warning" title="Transcription warnings">
            <ul className="plain-list">
              {inspection.warnings.map((warning) => (
                <li key={warning}>{warning}</li>
              ))}
            </ul>
          </Notice>
        )}
      </div>

      <div className="panel">
        <div className="panel-heading">
          <h3>Candidate notes</h3>
          <Badge tone="muted">READ-ONLY</Badge>
        </div>
        <p className="panel-intro">
          {events.length} event{events.length === 1 ? "" : "s"} in{" "}
          <span className="mono">{candidate.melody_id}</span>. Source:{" "}
          <span className="mono">{candidate.source}</span>.
        </p>
        {events.length > 0 && (
          <div className="preview-playback candidate-playback">
            <button type="button" className="secondary" onClick={() => void handleCandidatePlayback()}>
              {candidatePlayback !== null ? "Stop" : "Play Candidate Melody"}
            </button>
            {candidatePlaybackError !== null && (
              <Notice tone="warning" title="Audio preview unavailable">
                <p>{candidatePlaybackError}</p>
              </Notice>
            )}
          </div>
        )}
        {events.length === 0 ? (
          <EmptyState title="No events">
            <p>The estimator returned no events above the configured thresholds.</p>
          </EmptyState>
        ) : (
          <>
            <PianoRoll
              events={events}
              speedKmh={speedKmh}
              activeNoteIndex={activeNoteIndex}
            />
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th scope="col">Index</th>
                    <th scope="col">Start (s)</th>
                    <th scope="col">Duration (s)</th>
                    <th scope="col">Pitch (Hz) · Note</th>
                    <th scope="col">Confidence</th>
                  </tr>
                </thead>
                <tbody>
                  {events.map((event, index) => (
                    <tr key={event.id} className={activeNoteIndex === index ? "active-note-row" : undefined}>
                      <td className="mono">{index + 1}</td>
                      <td className="mono">{event.start_time_s.toFixed(3)}</td>
                      <td className="mono">{event.duration_s.toFixed(3)}</td>
                      <td className="mono">{formatHzWithNote(event.pitch_hz)}</td>
                      <td className="mono">{formatConfidence(event.confidence)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
        <p className="hint">
          <Hash size={13} aria-hidden="true" /> Candidate hashes are produced only after Stage 2.
          This table is not a confirmation.
        </p>
      </div>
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