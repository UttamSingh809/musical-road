import {
  FileImage,
  FileJson,
  FileSpreadsheet,
  ScanSearch,
} from "lucide-react";
import { useState, type FormEvent } from "react";

import { artifactUrl } from "../api";
import type { ApiFailure, CompileResponse, ConfirmResponse } from "../types";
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

interface Stage3Props {
  runId: string | null;
  confirmed: ConfirmResponse | null;
  compile: CompileResponse | null;
  svg: string | null;
  busy: boolean;
  failure: ApiFailure | null;
  onCompile: (input: {
    runId: string;
    speedKmh: number;
    widthMm: number;
    depthMm: number;
  }) => Promise<void>;
}

export function Stage3({
  runId,
  confirmed,
  compile,
  svg,
  busy,
  failure,
  onCompile,
}: Stage3Props) {
  const [speedKmh, setSpeedKmh] = useState(60);
  const [widthMm, setWidthMm] = useState(24);
  const [depthMm, setDepthMm] = useState(4);
  const [clientError, setClientError] = useState<string | null>(null);

  const locked = confirmed === null || runId === null;

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (locked || runId === null) {
      setClientError("Confirm the candidate in Stage 2 before compiling.");
      return;
    }
    if (speedKmh <= 0 || widthMm <= 0 || depthMm <= 0) {
      setClientError("Speed, width, and depth must all be greater than zero.");
      return;
    }
    setClientError(null);
    void onCompile({ runId, speedKmh, widthMm, depthMm });
  };

  const stageBadge = compile !== null ? (
    <Badge tone="amber">PROPOSAL COMPILED</Badge>
  ) : confirmed !== null ? (
    <Badge tone="muted">READY TO COMPILE</Badge>
  ) : (
    <Badge tone="muted">LOCKED</Badge>
  );

  return (
    <Stage
      number={3}
      title="Compile & Preview"
      subtitle="Build the theoretical chainage geometry, render the SVG preview, and expose the project artifacts."
      badge={stageBadge}
    >
      {locked ? (
        <LockedPanel>
          Confirm the candidate in Stage 2. Compile is blocked for transcribed melodies
          without a valid ConfirmationRecord.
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
                    min={0.1}
                    max={60}
                    step={0.1}
                    value={speedKmh}
                    onChange={(event) => setSpeedKmh(Number(event.currentTarget.value))}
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
                  <PreviewSvg svg={svg} />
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