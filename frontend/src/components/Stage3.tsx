import {
  FileImage,
  FileJson,
  FileSpreadsheet,
  ScanSearch,
} from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";

import { artifactUrl } from "../api";
import { playMelodyEvents, type PreviewStopHandle } from "../lib/audioPreview";
import type { ApiFailure, CandidateMelody, CompileResponse, ConfirmResponse } from "../types";
import { formatMetres, truncateHash } from "../utils";
import {
  Badge,
  CopyButton,
  LockedPanel,
  Metric,
  Notice,
  Stage,
} from "../ui";
import { PreviewSvg } from "./PreviewSvg";

interface GrooveRow {
  segmentId: string;
  chainageM: number;
  repetitionDistanceM: number;
  pitchHz: number;
}

interface GrooveSegment {
  firstChainageM: number;
  lastChainageM: number;
  lastRepetitionDistanceM: number;
  pitchHz: number;
}

function parseGrooveEvents(csv: string, speedKmh: number): Array<{
  pitch_hz: number;
  start_time_s: number;
  duration_s: number;
}> {
  const lines = csv.trim().split(/\r?\n/);
  if (lines.length < 2) return [];

  const headers = lines[0].split(",").map((header) => header.trim());
  const columns = {
    segmentId: headers.indexOf("segment_id"),
    chainage: headers.indexOf("chainage_m"),
    repetitionDistance: headers.indexOf("repetition_distance_m"),
    pitch: headers.indexOf("predicted_frequency_hz"),
  };
  if (Object.values(columns).some((index) => index < 0)) {
    throw new Error("grooves.csv is missing a required pitch or chainage column.");
  }

  const rows: GrooveRow[] = lines.slice(1).filter((line) => line.trim() !== "").map((line) => {
    const values = line.split(",");
    const row: GrooveRow = {
      segmentId: values[columns.segmentId]?.trim() ?? "",
      chainageM: Number(values[columns.chainage]),
      repetitionDistanceM: Number(values[columns.repetitionDistance]),
      pitchHz: Number(values[columns.pitch]),
    };
    if (
      row.segmentId === "" ||
      !Number.isFinite(row.chainageM) ||
      !Number.isFinite(row.repetitionDistanceM) ||
      !Number.isFinite(row.pitchHz) ||
      row.pitchHz <= 0
    ) {
      throw new Error("grooves.csv contains an invalid segment, pitch, or chainage value.");
    }
    return row;
  });

  const segments = new Map<string, GrooveSegment>();
  rows.forEach((row) => {
    const segment = segments.get(row.segmentId);
    if (segment === undefined) {
      segments.set(row.segmentId, {
        firstChainageM: row.chainageM,
        lastChainageM: row.chainageM,
        lastRepetitionDistanceM: row.repetitionDistanceM,
        pitchHz: row.pitchHz,
      });
      return;
    }
    if (row.chainageM < segment.firstChainageM) {
      segment.firstChainageM = row.chainageM;
      segment.pitchHz = row.pitchHz;
    }
    if (row.chainageM > segment.lastChainageM) {
      segment.lastChainageM = row.chainageM;
      segment.lastRepetitionDistanceM = row.repetitionDistanceM;
    }
  });

  const speedMps = speedKmh / 3.6;
  return [...segments.values()]
    .sort((left, right) => left.firstChainageM - right.firstChainageM)
    .map((segment) => ({
      pitch_hz: segment.pitchHz,
      start_time_s: segment.firstChainageM / speedMps,
      duration_s:
        (segment.lastChainageM +
          segment.lastRepetitionDistanceM -
          segment.firstChainageM) /
        speedMps,
    }));
}

interface Stage3Props {
  runId: string | null;
  speedKmh: number;
  onSpeedChange: (speedKmh: number) => void;
  confirmed: ConfirmResponse | null;
  melody: CandidateMelody | null;
  compile: CompileResponse | null;
  svg: string | null;
  busy: boolean;
  failure: ApiFailure | null;
  onCompile: (input: {
    runId: string | null;
    melody: CandidateMelody | null;
    speedKmh: number;
    widthMm: number;
    depthMm: number;
    preserveRests: boolean;
  }) => Promise<void>;
}

export function Stage3({
  runId,
  speedKmh,
  onSpeedChange,
  confirmed,
  melody,
  compile,
  svg,
  busy,
  failure,
  onCompile,
}: Stage3Props) {
  const [widthMm, setWidthMm] = useState(24);
  const [depthMm, setDepthMm] = useState(4);
  const [preserveRests, setPreserveRests] = useState(false);
  const [speedDriftPercent, setSpeedDriftPercent] = useState(100);
  const [clientError, setClientError] = useState<string | null>(null);
  const [compiledPlayback, setCompiledPlayback] = useState<PreviewStopHandle | null>(null);
  const [playbackTimeS, setPlaybackTimeS] = useState<number | null>(null);
  const [playbackError, setPlaybackError] = useState<string | null>(null);
  const [grooveEvents, setGrooveEvents] = useState<Array<{
    pitch_hz: number;
    start_time_s: number;
    duration_s: number;
  }> | null>(null);

  const locked = melody?.source === "manual"
    ? melody.events.length === 0
    : confirmed === null || runId === null;

  useEffect(() => {
    return () => compiledPlayback?.stop();
  }, [compiledPlayback]);

  useEffect(() => {
    compiledPlayback?.stop();
    setCompiledPlayback(null);
    setPlaybackTimeS(null);
    setGrooveEvents(null);
    setPlaybackError(null);
    if (compile === null) return;
    let cancelled = false;
    const currentRunId = runId ?? compile.run_id;
    void fetch(artifactUrl(currentRunId, "grooves.csv"))
      .then(async (response) => {
        if (!response.ok) throw new Error("grooves.csv could not be loaded");
        return response.text();
      })
      .then((text) => {
        const events = parseGrooveEvents(text, compile.speed_kmh);
        if (!cancelled) {
          setGrooveEvents(events);
          if (events.length === 0) {
            setPlaybackError("Compiled grooves.csv contains no groove pitches.");
          }
        }
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          setPlaybackError(
            error instanceof Error ? error.message : "Could not load compiled pitches.",
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, [compile?.project_hash, compile?.run_id, compile?.speed_kmh, runId]);

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (locked) {
      setClientError(
        melody?.source === "manual"
          ? "Add at least one note in Manual Melody before compiling."
          : "Confirm the melody in Stage 2 (or switch to Manual Melody) before compiling.",
      );
      return;
    }
    if (melody?.source !== "manual" && runId === null) {
      setClientError("Confirm the melody in Stage 2 (or switch to Manual Melody) before compiling.");
      return;
    }
    if (speedKmh <= 0 || widthMm <= 0 || depthMm <= 0) {
      setClientError("Speed, width, and depth must all be greater than zero.");
      return;
    }
    setClientError(null);
    void onCompile({
      runId,
      melody: melody?.source === "manual" ? melody : null,
      speedKmh,
      widthMm,
      depthMm,
      preserveRests,
    });
  };

  const handleCompiledPlayback = async () => {
    if (compiledPlayback !== null) {
      compiledPlayback.stop();
      setCompiledPlayback(null);
      return;
    }
    if (grooveEvents === null) {
      setPlaybackError("Compiled groove pitches are still loading.");
      return;
    }
    if (grooveEvents.length === 0) {
      setPlaybackError("No groove pitches are available for playback.");
      return;
    }
    const result = await playMelodyEvents(grooveEvents, {
      playbackRate: speedDriftPercent / 100,
      onProgress: setPlaybackTimeS,
      onPlaybackEnd: () => {
        setCompiledPlayback(null);
        setPlaybackTimeS(null);
      },
    });
    if (result.handle === undefined) {
      setPlaybackError(result.error);
      return;
    }
    setPlaybackError(null);
    setCompiledPlayback(result.handle);
  };

  const stageBadge = compile !== null ? (
    <Badge tone="amber">PROPOSAL COMPILED</Badge>
  ) : melody?.source === "manual" && melody.events.length > 0 ? (
    <Badge tone="muted">READY TO COMPILE</Badge>
  ) : confirmed !== null ? (
    <Badge tone="muted">READY TO COMPILE</Badge>
  ) : (
    <Badge tone="muted">LOCKED</Badge>
  );
  const compiledDurationS =
    compile === null ? 0 : compile.total_length_m / (compile.speed_kmh / 3.6);
  const playheadProgress =
    playbackTimeS === null || compiledDurationS <= 0
      ? null
      : playbackTimeS / compiledDurationS;

  return (
    <Stage
      number={3}
      title="Compile & Preview"
      subtitle="Set design speed and groove dimensions to generate the theoretical road layout."
      badge={stageBadge}
    >
      {locked ? (
        <LockedPanel>
          {melody?.source === "manual"
            ? "Add at least one note in Manual Melody to unlock compilation."
            : "Confirm the melody in Stage 2 (or switch to Manual Melody) to unlock compilation."}
        </LockedPanel>
      ) : (
        <div className="grid grid-compile">
          <div className="stack">
            <form className="panel" onSubmit={handleSubmit}>
              <div className="panel-heading">
                <h3>Design parameters</h3>
                <ScanSearch size={18} aria-hidden="true" />
              </div>

              <div className="field-row field-row-three">
                <label className="field">
                  <span className="field-label">Speed (km/h)</span>
                  <input
                    type="number"
                    min={0}
                    max={60}
                    step={0.1}
                    value={speedKmh}
                    onChange={(event) => onSpeedChange(Number(event.currentTarget.value))}
                  />
                  <span className="field-hint">{(speedKmh / 3.6).toFixed(3)} m/s</span>
                </label>
                <label className="field">
                  <span className="field-label">Groove width (mm)</span>
                  <input
                    type="number"
                    min={0.1}
                    step={0.1}
                    value={widthMm}
                    onChange={(event) => setWidthMm(Number(event.currentTarget.value))}
                  />
                  <span className="field-hint">{(widthMm / 1000).toFixed(4)} m</span>
                </label>
                <label className="field">
                  <span className="field-label">Groove depth (mm)</span>
                  <input
                    type="number"
                    min={0.1}
                    step={0.1}
                    value={depthMm}
                    onChange={(event) => setDepthMm(Number(event.currentTarget.value))}
                  />
                  <span className="field-hint">{(depthMm / 1000).toFixed(4)} m</span>
                </label>
              </div>

              <label className="check-field">
                <input
                  type="checkbox"
                  checked={preserveRests}
                  onChange={(event) => setPreserveRests(event.currentTarget.checked)}
                />
                <span>Preserve musical rests (ungrooved gaps)</span>
              </label>

              <button type="submit" className="primary" disabled={busy}>
                {busy ? (
                  <>
                    <span className="button-spinner" aria-hidden="true" /> Compiling proposal…
                  </>
                ) : (
                  <>
                    <ScanSearch size={16} aria-hidden="true" /> Compile Proposal
                  </>
                )}
              </button>

              {clientError !== null && (
                <Notice tone="warning" title="Local input check">
                  <p>{clientError}</p>
                </Notice>
              )}
              {failure !== null && <InlineFailure failure={failure} />}
            </form>

            <Notice tone="proposal" title="Theoretical proposal only">
              <p>
                Theoretical proposal — not a construction specification. Requires professional
                civil, traffic, acoustics, and safety engineering review, authority approval,
                and controlled validation.
              </p>
            </Notice>
          </div>

          <div className="stack">
            {compile !== null ? (
              <>
                <div className="panel">
                  <div className="panel-heading">
                    <h3>Compiled proposal</h3>
                    <Badge tone="amber">PROPOSAL</Badge>
                  </div>
                  <div className="metric-grid">
                    <HashLine label="Project hash" value={compile.project_hash} />
                    <Metric label="Events" value={String(compile.event_count)} />
                    <Metric label="Total length" value={formatMetres(compile.total_length_m)} />
                    <Metric
                      label="Hard failures"
                      value={String(compile.hard_failures)}
                      hint={compile.hard_failures === 0 ? "none" : "resolve before review"}
                    />
                    <Metric
                      label="Speed"
                      value={`${compile.speed_kmh} km/h`}
                      hint={`source: ${compile.source_kind}`}
                    />
                    <Metric
                      label="Rests"
                      value={compile.preserve_rests ? "Preserved" : "Packed"}
                    />
                    <Metric label="Confirmed" value={compile.confirmed ? "Yes" : "No"} />
                  </div>

                  {compile.warnings.length > 0 && (
                    <Notice tone="warning" title="Compile warnings">
                      <ul className="plain-list">
                        {compile.warnings.map((warning) => (
                          <li key={warning}>{warning}</li>
                        ))}
                      </ul>
                    </Notice>
                  )}

                  <div className="preview-playback">
                    <label className="field">
                      <span className="field-label">Playback speed drift (%)</span>
                      <input
                        type="range"
                        min={80}
                        max={120}
                        step={1}
                        value={speedDriftPercent}
                        onChange={(event) => setSpeedDriftPercent(Number(event.currentTarget.value))}
                        aria-label="Playback speed drift (%)"
                      />
                      <span className="field-hint">
                        {speedDriftPercent}% ({(compile.speed_kmh * speedDriftPercent / 100).toFixed(1)} km/h preview)
                      </span>
                    </label>
                    <button
                      type="button"
                      className="secondary"
                      onClick={() => void handleCompiledPlayback()}
                      disabled={
                        compiledPlayback === null &&
                        (grooveEvents === null || grooveEvents.length === 0)
                      }
                    >
                      {compiledPlayback !== null ? "Stop" : "Play Compiled Pitches"}
                    </button>
                    {playbackError !== null && (
                      <Notice tone="warning" title="Audio preview unavailable">
                        <p>{playbackError}</p>
                      </Notice>
                    )}
                  </div>

                  <div className="download-row">
                    <a
                      className="download-button"
                      href={artifactUrl(runId ?? compile.run_id, "project.json")}
                      download="project.json"
                    >
                      <FileJson size={15} aria-hidden="true" /> project.json
                    </a>
                    <a
                      className="download-button"
                      href={artifactUrl(runId ?? compile.run_id, "grooves.csv")}
                      download="grooves.csv"
                    >
                      <FileSpreadsheet size={15} aria-hidden="true" /> grooves.csv
                    </a>
                    <a
                      className="download-button"
                      href={artifactUrl(runId ?? compile.run_id, "preview.svg")}
                      download="preview.svg"
                    >
                      <FileImage size={15} aria-hidden="true" /> preview.svg
                    </a>
                  </div>
                </div>

                <div className="panel">
                  <div className="panel-heading">
                    <h3>Proposal preview</h3>
                    <Badge tone="muted">SVG</Badge>
                  </div>
                  <PreviewSvg
                    svg={svg}
                    resetKey={compile.project_hash}
                    playheadProgress={playheadProgress}
                  />
                </div>
              </>
            ) : (
              <div className="panel">
                <div className="panel-heading">
                  <h3>Preview</h3>
                  <Badge tone="muted">NOT COMPILED</Badge>
                </div>
                <div className="preview-empty">
                  <p>
                    Compile a proposal to render the chainage SVG and expose the
                    project.json, grooves.csv, and preview.svg downloads.
                  </p>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </Stage>
  );
}

function HashLine({ label, value }: { label: string; value: string }) {
  return (
    <div className="hash-line">
      <span className="hash-label">{label}</span>
      <span className="mono hash-value" title={value}>
        {truncateHash(value)}
      </span>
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