import {
  AlertTriangle,
  CheckCheck,
  FileDown,
  RefreshCw,
  ShieldAlert,
} from "lucide-react";
import { useState, type FormEvent } from "react";

import { artifactUrl } from "../api";
import type {
  ApiFailure,
  CompileResponse,
  DxfExportResponse,
  ReproduceResponse,
} from "../types";
import { formatTimestamp, truncateHash } from "../utils";
import {
  Badge,
  CopyButton,
  EmptyState,
  LockedPanel,
  Notice,
  Stage,
} from "../ui";

interface Stage4Props {
  runId: string | null;
  compile: CompileResponse | null;
  reproduce: ReproduceResponse | null;
  dxf: DxfExportResponse | null;
  busy: boolean;
  failure: ApiFailure | null;
  onReproduce: () => Promise<void>;
  onExport: (input: {
    runId: string;
    reviewer: string;
    acknowledgmentText: string;
  }) => Promise<void>;
}

export function Stage4({
  runId,
  compile,
  reproduce,
  dxf,
  busy,
  failure,
  onReproduce,
  onExport,
}: Stage4Props) {
  const [reviewer, setReviewer] = useState("");
  const [acknowledgmentText, setAcknowledgmentText] = useState("");
  const [clientError, setClientError] = useState<string | null>(null);

  const locked = compile === null || runId === null;
  const matched = reproduce?.matched === true;
  const canExport =
    !locked && !busy && matched && reviewer.trim() !== "" && acknowledgmentText.trim() !== "";

  const handleVerify = () => {
    void onReproduce();
  };

  const handleExport = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (locked || runId === null) {
      setClientError("Compile a proposal before exporting a DXF.");
      return;
    }
    if (!matched) {
      setClientError("Verify reproducibility with a MATCH first; the export is locked otherwise.");
      return;
    }
    if (reviewer.trim() === "") {
      setClientError("Reviewer name is required.");
      return;
    }
    if (acknowledgmentText.trim() === "") {
      setClientError("Acknowledgment text is required.");
      return;
    }
    setClientError(null);
    void onExport({ runId, reviewer, acknowledgmentText });
  };

  const stageBadge = reproduce?.matched
    ? <Badge tone="ok">REPRODUCIBLE</Badge>
    : reproduce !== null
      ? <Badge tone="danger">MISMATCH</Badge>
      : compile !== null
        ? <Badge tone="muted">UNVERIFIED</Badge>
        : <Badge tone="muted">LOCKED</Badge>;

  return (
    <Stage
      number={4}
      title="Reproduce & Proposal DXF Export"
      subtitle="Verify deterministic reproduction, then bind a reviewer acknowledgment to a PROPOSAL_* DXF."
      badge={stageBadge}
    >
      {locked ? (
        <LockedPanel>
          Compile a proposal in Stage 3. Reproducibility verification and DXF export stay
          locked until a compiled project exists.
        </LockedPanel>
      ) : (
        <div className="grid grid-two">
          <div className="stack">
            <div className="panel">
              <div className="panel-heading">
                <h3>Reproducibility</h3>
                {reproduce?.matched ? (
                  <Badge tone="ok">MATCHED</Badge>
                ) : reproduce !== null ? (
                  <Badge tone="danger">MISMATCH</Badge>
                ) : (
                  <Badge tone="muted">NOT VERIFIED</Badge>
                )}
              </div>

              <button type="button" className="secondary" onClick={handleVerify} disabled={busy}>
                {busy ? (
                  <>
                    <span className="button-spinner" aria-hidden="true" /> Verifying…
                  </>
                ) : (
                  <>
                    <RefreshCw size={16} aria-hidden="true" /> Verify Reproducibility
                  </>
                )}
              </button>

              {reproduce === null ? (
                <EmptyState title="Not verified yet">
                  <p>
                    Rebuild the project from its recorded provenance and compare the project
                    self-hash and every artifact link.
                  </p>
                </EmptyState>
              ) : (
                <div className="reproduce-result">
                  <div className={`result-banner${reproduce.matched ? " result-ok" : " result-bad"}`}>
                    {reproduce.matched ? <CheckCheck size={18} aria-hidden="true" /> : <AlertTriangle size={18} aria-hidden="true" />}
                    <span>{reproduce.matched ? "MATCHED" : "MISMATCH"}</span>
                  </div>
                  <HashLine label="Expected project hash" value={reproduce.expected_hash} />
                  <HashLine label="Actual project hash" value={reproduce.actual_hash} />
                  {reproduce.mismatched_links.length > 0 && (
                    <div className="mismatch-links">
                      <p className="sub-label">Mismatched links</p>
                      <ul className="plain-list">
                        {reproduce.mismatched_links.map((link) => (
                          <li key={link} className="mono">
                            {link}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                  <p className="panel-intro">{reproduce.details}</p>
                </div>
              )}
            </div>

            <Notice tone={matched ? "ok" : "warning"} title={matched ? "Reproducibility confirmed" : "Export locked"}>
              <p>
                {matched
                  ? "The rebuilt project matches its recorded hash. A proposal DXF may be exported with a reviewer acknowledgment."
                  : "The export endpoint refuses to run unless reproduce() matches. Resolve any mismatch before attempting a DXF."}
              </p>
            </Notice>
          </div>

          <div className="stack">
            <form className="panel" onSubmit={handleExport}>
              <div className="panel-heading">
                <h3>Proposal DXF export</h3>
                <Badge tone="amber">PROPOSAL*</Badge>
              </div>

              <p className="export-label">
                <ShieldAlert size={16} aria-hidden="true" /> PROPOSAL* layer DXF (not for
                construction)
              </p>

              <label className="field">
                <span className="field-label">Reviewer Name</span>
                <input
                  type="text"
                  value={reviewer}
                  onChange={(event) => setReviewer(event.currentTarget.value)}
                  placeholder="e.g. A. Reviewer"
                  autoComplete="name"
                />
              </label>

              <label className="field">
                <span className="field-label">Acknowledgment text</span>
                <textarea
                  value={acknowledgmentText}
                  onChange={(event) => setAcknowledgmentText(event.currentTarget.value)}
                  placeholder="Type the acknowledgment you want recorded with this project hash"
                  rows={4}
                />
              </label>

              <button type="submit" className="primary" disabled={!canExport}>
                {busy ? (
                  <>
                    <span className="button-spinner" aria-hidden="true" /> Exporting proposal DXF…
                  </>
                ) : (
                  <>
                    <FileDown size={16} aria-hidden="true" /> Export Proposal DXF
                  </>
                )}
              </button>

              {!matched && reproduce !== null && (
                <Notice tone="warning" title="Reproducibility must match">
                  <p>
                    The DXF export is disabled until Verify Reproducibility reports MATCHED.
                  </p>
                </Notice>
              )}
              {reproduce === null && (
                <Notice tone="info" title="Verify first">
                  <p>
                    Run Verify Reproducibility. The backend also refuses to export when the
                    reproduction does not match.
                  </p>
                </Notice>
              )}
              {clientError !== null && (
                <Notice tone="warning" title="Local input check">
                  <p>{clientError}</p>
                </Notice>
              )}
              {failure !== null && <InlineFailure failure={failure} />}
            </form>

            {dxf !== null ? (
              <div className="panel">
                <div className="panel-heading">
                  <h3>Proposal DXF written</h3>
                  <Badge tone="ok">EXPORT READY</Badge>
                </div>
                <div className="hash-grid">
                  <HashLine label="DXF SHA-256" value={dxf.sha256} />
                </div>
                <dl className="definition-list">
                  <div>
                    <dt>Artifact</dt>
                    <dd className="mono">{dxf.artifact_name}</dd>
                  </div>
                  <div>
                    <dt>Reviewer</dt>
                    <dd>{dxf.reviewer}</dd>
                  </div>
                  <div>
                    <dt>Acknowledged (UTC)</dt>
                    <dd>{formatTimestamp(dxf.acknowledged_utc)}</dd>
                  </div>
                </dl>
                <Notice tone="proposal" title="PROPOSAL* layer DXF (not for construction)">
                  <p>{dxf.layer_prefix_note}</p>
                </Notice>
                <a
                  className="download-button"
                  href={artifactUrl(runId ?? dxf.run_id, dxf.artifact_name)}
                  download={dxf.artifact_name}
                >
                  <FileDown size={15} aria-hidden="true" /> {dxf.artifact_name}
                </a>
              </div>
            ) : (
              <div className="panel">
                <div className="panel-heading">
                  <h3>Export status</h3>
                  <Badge tone="muted">NOT WRITTEN</Badge>
                </div>
                <EmptyState title="No proposal DXF yet">
                  <p>
                    A matching reproduction plus a reviewer acknowledgment produces
                    proposal.dxf on PROPOSAL_* layers.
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