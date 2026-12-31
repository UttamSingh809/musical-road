import { AudioLines, RotateCcw, ShieldAlert } from "lucide-react";
import { useState } from "react";

import { ApiError, api, fetchSvg } from "./api";
import { Stage1 } from "./components/Stage1";
import { Stage2 } from "./components/Stage2";
import { Stage3 } from "./components/Stage3";
import { Stage4 } from "./components/Stage4";
import { ManualMelody } from "./components/ManualMelody";
import type { ApiFailure, CandidateMelody, Stage, WorkbenchState } from "./types";
import { ThemeToggle, WorkflowProgress, type WorkflowStatus } from "./ui";

type TranscribeInput = {
  file: File;
  estimator: string;
  hop_length: number;
  min_note_duration_s: number;
};

type ConfirmInput = {
  runId: string;
  confirmer: string;
  reviewSummary: string;
};

type CompileInput = {
  runId: string | null;
  melody: CandidateMelody | null;
  speedKmh: number;
  widthMm: number;
  depthMm: number;
  preserveRests: boolean;
};

type ExportInput = {
  runId: string;
  reviewer: string;
  acknowledgmentText: string;
};

const EMPTY_STATE: WorkbenchState = {
  runId: null,
  candidate: null,
  inspection: null,
  confirmed: null,
  compile: null,
  svg: null,
  reproduce: null,
  dxf: null,
};

function failureFrom(error: unknown): ApiFailure {
  if (error instanceof ApiError) {
    return { status: error.status, message: error.message };
  }
  if (error instanceof Error) {
    return { status: 0, message: error.message };
  }
  return { status: 0, message: "Unknown error" };
}

export default function App() {
  const [state, setState] = useState<WorkbenchState>(EMPTY_STATE);
  const [mode, setMode] = useState<"audio" | "manual">("audio");
  const [manualMelody, setManualMelody] = useState<CandidateMelody | null>(null);
  const [speedKmh, setSpeedKmh] = useState(60);
  const [failure, setFailure] = useState<{ stage: Stage; failure: ApiFailure } | null>(null);
  const [busy, setBusy] = useState<Stage | null>(null);

  const clearAfter = (stage: Stage) => {
    setState((current) => {
      const next: WorkbenchState = { ...current };
      if (stage <= 1) {
        next.confirmed = null;
        next.compile = null;
        next.svg = null;
        next.reproduce = null;
        next.dxf = null;
      }
      if (stage <= 2) {
        next.compile = null;
        next.svg = null;
        next.reproduce = null;
        next.dxf = null;
      }
      if (stage <= 3) {
        next.reproduce = null;
        next.dxf = null;
      }
      return next;
    });
  };

  const handleTranscribe: (input: TranscribeInput) => Promise<void> = async (input) => {
    setBusy(1);
    setFailure(null);
    try {
      const result = await api.transcribe(input);
      clearAfter(1);
      setState({
        runId: result.run_id,
        candidate: result.candidate_melody,
        inspection: result.inspection,
        confirmed: null,
        compile: null,
        svg: null,
        reproduce: null,
        dxf: null,
      });
    } catch (error) {
      setFailure({ stage: 1, failure: failureFrom(error) });
    } finally {
      setBusy(null);
    }
  };

  const handleConfirm: (input: ConfirmInput) => Promise<void> = async (input) => {
    setBusy(2);
    setFailure(null);
    try {
      const result = await api.confirm({
        run_id: input.runId,
        confirmer: input.confirmer,
        review_summary: input.reviewSummary,
      });
      clearAfter(2);
      setState((current) => ({ ...current, confirmed: result }));
    } catch (error) {
      setFailure({ stage: 2, failure: failureFrom(error) });
    } finally {
      setBusy(null);
    }
  };

  const handleTranspose = async (semitones: number) => {
    if (state.runId === null) return;
    setBusy(1);
    setFailure(null);
    try {
      const result = await api.transpose({ run_id: state.runId, semitones });
      setState((current) => ({
        ...current,
        runId: result.run_id,
        candidate: result.candidate_melody,
        confirmed: null,
        compile: null,
        svg: null,
        reproduce: null,
        dxf: null,
      }));
    } catch (error) {
      setFailure({ stage: 1, failure: failureFrom(error) });
    } finally {
      setBusy(null);
    }
  };

  const handleCompile: (input: CompileInput) => Promise<void> = async (input) => {
    setBusy(3);
    setFailure(null);
    try {
      const result = input.melody !== null
        ? await api.compile({
            melody: input.melody,
            speed_kmh: input.speedKmh,
            width_mm: input.widthMm,
            depth_mm: input.depthMm,
            preserve_rests: input.preserveRests,
          })
        : await api.compile({
            run_id: input.runId as string,
            speed_kmh: input.speedKmh,
            width_mm: input.widthMm,
            depth_mm: input.depthMm,
            preserve_rests: input.preserveRests,
          });
      let svg: string | null = null;
      try {
        svg = await fetchSvg(result.run_id);
      } catch {
        svg = null;
      }
      clearAfter(3);
      setState((current) => ({ ...current, runId: result.run_id, compile: result, svg }));
    } catch (error) {
      setFailure({ stage: 3, failure: failureFrom(error) });
    } finally {
      setBusy(null);
    }
  };

  const handleReproduce = async () => {
    const runId = state.runId ?? state.compile?.run_id ?? null;
    if (runId === null) {
      return;
    }
    setBusy(4);
    setFailure(null);
    try {
      const result = await api.reproduce(runId);
      setState((current) => ({
        ...current,
        reproduce: result,
        dxf: result.matched ? current.dxf : null,
      }));
    } catch (error) {
      setFailure({ stage: 4, failure: failureFrom(error) });
    } finally {
      setBusy(null);
    }
  };

  const handleExport: (input: ExportInput) => Promise<void> = async (input) => {
    setBusy(4);
    setFailure(null);
    try {
      const result = await api.exportDxf({
        run_id: input.runId,
        reviewer: input.reviewer,
        acknowledgment_text: input.acknowledgmentText,
      });
      setState((current) => ({ ...current, dxf: result }));
    } catch (error) {
      setFailure({ stage: 4, failure: failureFrom(error) });
    } finally {
      setBusy(null);
    }
  };

  const handleReset = () => {
    setFailure(null);
    setBusy(null);
    setState(EMPTY_STATE);
    setManualMelody(null);
    setSpeedKmh(60);
  };

  const switchMode = (nextMode: "audio" | "manual") => {
    if (nextMode === mode) return;
    setMode(nextMode);
    setFailure(null);
    setBusy(null);
    setState(EMPTY_STATE);
  };

  const stageFailure = (stage: Stage): ApiFailure | null =>
    failure !== null && failure.stage === stage ? failure.failure : null;

  const manualReady = mode === "manual" && (manualMelody?.events.length ?? 0) > 0;
  const compileReady =
    mode === "manual"
      ? manualReady
      : state.confirmed !== null && state.runId !== null;
  const stepStatuses: Array<{
    number: 1 | 2 | 3 | 4;
    label: string;
    status: WorkflowStatus;
    unlocked: boolean;
  }> = [
    {
      number: 1,
      label: "Ingest",
      status: mode === "audio" && state.candidate !== null ? "Unconfirmed" : "Ready",
      unlocked: true,
    },
    {
      number: 2,
      label: "Confirm",
      status:
        mode === "manual"
          ? "Skipped (manual)"
          : state.confirmed !== null
            ? "Confirmed"
            : state.candidate !== null
              ? "Unconfirmed"
              : "Locked",
      unlocked: mode === "audio" && state.candidate !== null,
    },
    {
      number: 3,
      label: "Compile",
      status: state.compile !== null ? "Compiled" : compileReady ? "Ready" : "Locked",
      unlocked: compileReady,
    },
    {
      number: 4,
      label: "Verify & DXF",
      status:
        state.reproduce?.matched === true
          ? "Matched"
          : state.compile !== null
            ? "Ready"
            : "Locked",
      unlocked: state.compile !== null,
    },
  ];

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="statusbar">
          <div className="brand">
            <span className="brand-mark" aria-hidden="true">
              <AudioLines size={19} />
            </span>
            <div className="brand-text">
              <h1>Audio-to-Musical-Road</h1>
              <p>M11 local workbench · deterministic pipeline</p>
            </div>
          </div>
          <div className="status-meta">
            <div className="run-id">
              <span className="label">Run</span>
              <code title={state.runId ?? "no active run"}>
                {state.runId ?? "—"}
              </code>
            </div>
            <button
              type="button"
              className="icon-button"
              onClick={handleReset}
              aria-label="Reset workbench"
              title="Reset workbench"
            >
              <RotateCcw size={16} aria-hidden="true" />
            </button>
            <ThemeToggle />
          </div>
        </div>

        <div className="safety-banner" role="note">
          <ShieldAlert size={17} aria-hidden="true" />
          <p>
            <strong>Theoretical proposal only — not a construction specification.</strong>
          </p>
          <p className="safety-detail">
            Requires professional civil, traffic, acoustics, and safety engineering review.
          </p>
        </div>
        <WorkflowProgress steps={stepStatuses} />
      </header>

      <main className="workbench">
        <div className="mode-switch" role="tablist" aria-label="Melody input mode">
          <button
            type="button"
            role="tab"
            aria-selected={mode === "audio"}
            className={mode === "audio" ? "mode-button mode-active" : "mode-button"}
            onClick={() => switchMode("audio")}
          >
            Audio Transcription
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={mode === "manual"}
            className={mode === "manual" ? "mode-button mode-active" : "mode-button"}
            onClick={() => switchMode("manual")}
          >
            Manual Melody
          </button>
        </div>

        {mode === "audio" ? (
          <>
            <Stage1
              runId={state.runId}
              candidate={state.candidate}
              inspection={state.inspection}
              speedKmh={speedKmh}
              busy={busy === 1}
              failure={stageFailure(1)}
              onTranscribe={handleTranscribe}
              onTranspose={handleTranspose}
            />
            <Stage2
              runId={state.runId}
              candidate={state.candidate}
              confirmed={state.confirmed}
              busy={busy === 2}
              failure={stageFailure(2)}
              onConfirm={handleConfirm}
            />
          </>
        ) : (
          <section id="stage-1" className="stage" aria-labelledby="manual-melody-title">
            <header className="stage-header">
              <span className="stage-number" aria-hidden="true">01</span>
              <div className="stage-heading">
                <h2 id="manual-melody-title">Manual Melody Input</h2>
                <p>Define a melody directly. Manual source data does not require a transcription confirmation gate.</p>
              </div>
              <div className="stage-badge">
                <span className="badge badge-muted">{manualMelody ? "MANUAL MELODY READY" : "AWAITING NOTES"}</span>
              </div>
            </header>
            <div className="stage-body">
              <ManualMelody
                melody={manualMelody}
                speedKmh={speedKmh}
                onChange={setManualMelody}
              />
            </div>
          </section>
        )}
        <Stage3
          runId={state.runId}
          speedKmh={speedKmh}
          onSpeedChange={setSpeedKmh}
          confirmed={state.confirmed}
          melody={mode === "manual" ? manualMelody : state.candidate}
          compile={state.compile}
          svg={state.svg}
          busy={busy === 3}
          failure={stageFailure(3)}
          onCompile={handleCompile}
        />
        <Stage4
          runId={state.runId}
          compile={state.compile}
          reproduce={state.reproduce}
          dxf={state.dxf}
          busy={busy === 4}
          failure={stageFailure(4)}
          onReproduce={handleReproduce}
          onExport={handleExport}
        />

        <section className="workbench-notes" aria-label="Implementation notes">
          <div className="note-item">
            <span className="note-index">01</span>
            <div>
              <h3>Thin transport boundary</h3>
              <p>
                The web layer calls existing core functions and returns their outputs or typed
                errors. It does not implement physics, geometry, segmentation, hashing,
                constraints, or DXF logic.
              </p>
            </div>
          </div>
          <div className="note-item">
            <span className="note-index">02</span>
            <div>
              <h3>Ephemeral runs</h3>
              <p>
                Uploads and intermediates live under <code>ROAD_WEB_RUN_DIR</code> (default: system
                temporary storage). No audio is committed and no run directory is written into
                <code>data/</code> or the repository working tree.
              </p>
            </div>
          </div>
          <div className="note-item">
            <span className="note-index">03</span>
            <div>
              <h3>Gate integrity</h3>
              <p>
                Compilation requires a confirmed pair; DXF export requires a matched reproduction
                plus a reviewer acknowledgment. No bypass flag or endpoint exists.
              </p>
            </div>
          </div>
        </section>
      </main>

      <footer className="app-footer">
        <p>
          Theoretical proposal — not a construction specification. Requires professional civil,
          traffic, acoustics, and safety engineering review.
        </p>
        <p className="footer-meta">
          <ShieldAlert size={14} aria-hidden="true" /> Local-only deterministic pipeline · no audio
          committed · no bypass endpoints
        </p>
      </footer>
    </div>
  );
}