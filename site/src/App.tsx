import { useEffect, useMemo, useState } from "react";

const REPOSITORY = "https://github.com/UttamSingh809/musical-road";
const GITHUB_API = "https://api.github.com/repos/UttamSingh809/musical-road";
const SAFETY_SHORT = "Theoretical proposal only — not a construction specification.";
const SAFETY_FULL =
  "Theoretical proposal only — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review.";

type Theme = "dark" | "light";
type QuickstartTab = "install" | "workbench" | "cli";

type NotePreset = {
  name: string;
  hz: number;
  midi: number;
};

type Figure = {
  file: string;
  title: string;
  caption: string;
  alt: string;
};

const PRESETS: NotePreset[] = [
  { name: "G4", hz: 392, midi: 67 },
  { name: "A4", hz: 440, midi: 69 },
  { name: "B4", hz: 493.8833012561241, midi: 71 },
  { name: "C5", hz: 523.2511306011972, midi: 72 },
  { name: "E5", hz: 659.2551138257398, midi: 76 },
];

const NOTE_NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"];

const FIGURES: Figure[] = [
  {
    file: "feasibility_envelope.png",
    title: "Feasibility envelope",
    caption: "Repetition distance across pitch and speed, with the 30 mm hard floor.",
    alt: "Heatmap of theoretical repetition distance by vehicle speed and musical pitch, with a 30 millimetre floor.",
  },
  {
    file: "packed_vs_rests.png",
    title: "Packed vs. preserved rests",
    caption: "Compiler-generated G4–A4–B4–C5 layouts at 60 km/h.",
    alt: "Two chainage timelines compare packed and rest-preserved theoretical layouts, showing three ungrooved gaps.",
  },
  {
    file: "speed_drift_sensitivity.png",
    title: "Speed-drift sensitivity",
    caption: "Predicted frequency shift and tempo ratio for fixed C5 geometry.",
    alt: "Chart of predicted frequency shift in cents and effective tempo ratio across driving speeds.",
  },
];

const QUICKSTART: Record<QuickstartTab, { label: string; title: string; code: string }> = {
  install: {
    label: "Install",
    title: "Core setup",
    code: "uv sync --extra web",
  },
  workbench: {
    label: "Local Workbench",
    title: "Run the API and web client in separate terminals",
    code: `# Terminal 1 — repository root
uv run road serve --port 8000

# Terminal 2
cd frontend
npm ci
npm run dev`,
  },
  cli: {
    label: "CLI Pipeline",
    title: "Transcribe, review, confirm, then compile",
    code: `uv run road transcribe path/to/monophonic.wav --out out/candidate
uv run road melody confirm out/candidate/candidate_melody.json \\
  --as "Reviewer Name" \\
  --note "Reviewed the detected melody" \\
  --out out/confirmed
uv run road compile out/confirmed/confirmed_melody.json \\
  --speed-kmh 60 --width-mm 24 --depth-mm 4 \\
  --out out/layout --project-out out/project \\
  --require-confirmation --preserve-rests`,
  },
};

function hzToNoteLabel(hz: number): string {
  if (!Number.isFinite(hz) || hz <= 0) {
    return "—";
  }

  const midiNote = Math.round(69 + 12 * Math.log2(hz / 440));
  const noteName = NOTE_NAMES[((midiNote % 12) + 12) % 12];
  const octave = Math.floor(midiNote / 12) - 1;
  const equalTemperedHz = 440 * 2 ** ((midiNote - 69) / 12);
  const cents = Math.round(1200 * Math.log2(hz / equalTemperedHz));

  return `${noteName}${octave}${Math.abs(cents) >= 5 ? ` ${cents > 0 ? "+" : ""}${cents}¢` : ""}`;
}

function formatHzWithNote(hz: number): string {
  return `${Number.isFinite(hz) ? hz.toFixed(1) : "—"} Hz · ${hzToNoteLabel(hz)}`;
}

function storedTheme(): Theme {
  try {
    const saved = window.localStorage.getItem("musical-road-theme");
    return saved === "light" || saved === "dark" ? saved : "dark";
  } catch {
    return "dark";
  }
}

function RoadMark() {
  return (
    <svg aria-hidden="true" className="brand-mark" viewBox="0 0 42 42" fill="none">
      <rect x="1" y="1" width="40" height="40" rx="12" className="brand-mark-frame" />
      <path d="M13 33 18 9M29 33 24 9" className="brand-mark-road" />
      <path d="M21 12v5m0 4v5m0 4v2" className="brand-mark-dash" />
    </svg>
  );
}

function ArrowIcon({ diagonal = false }: { diagonal?: boolean }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 16 16" fill="none" className="icon">
      {diagonal ? (
        <path d="M4 12 12 4M5 4h7v7" />
      ) : (
        <path d="M2.5 8h10m-4-4 4 4-4 4" />
      )}
    </svg>
  );
}

function ThemeIcon({ theme }: { theme: Theme }) {
  return theme === "dark" ? (
    <svg aria-hidden="true" viewBox="0 0 20 20" fill="none" className="icon">
      <circle cx="10" cy="10" r="3.5" />
      <path d="M10 1.8v2m0 12.4v2m8.2-8.2h-2M3.8 10h-2m14.1-5.9-1.4 1.4M5.5 14.5l-1.4 1.4m11.8 0-1.4-1.4M5.5 5.5 4.1 4.1" />
    </svg>
  ) : (
    <svg aria-hidden="true" viewBox="0 0 20 20" fill="none" className="icon">
      <path d="M16.8 12.8A7.2 7.2 0 0 1 7.2 3.2a7.3 7.3 0 1 0 9.6 9.6Z" />
    </svg>
  );
}

function HeroDiagram() {
  const designSpeedKmh = 60;
  const grooveWidthMm = 24;
  const scale = 3.15;

  return (
    <svg
      className="hero-diagram"
      viewBox="0 0 520 360"
      role="img"
      aria-labelledby="hero-diagram-title hero-diagram-desc"
    >
      <title id="hero-diagram-title">Theoretical groove spacing at 60 km/h</title>
      <desc id="hero-diagram-desc">
        Four proportional repetition-distance cells for G4 through C5. Each cell marks a
        24 millimetre groove and a 4 millimetre depth.
      </desc>
      <defs>
        <pattern id="diagram-grid" width="24" height="24" patternUnits="userSpaceOnUse">
          <path d="M24 0H0V24" className="diagram-grid-line" />
        </pattern>
      </defs>
      <rect width="520" height="360" rx="18" className="diagram-surface" />
      <rect width="520" height="360" rx="18" fill="url(#diagram-grid)" />
      <text x="26" y="35" className="diagram-kicker">REPETITION DISTANCE / NOTE</text>
      <text x="26" y="58" className="diagram-heading">One pitch cycle, shown to scale</text>
      <text x="494" y="36" textAnchor="end" className="diagram-speed mono">
        {designSpeedKmh} km/h
      </text>

      {PRESETS.slice(0, 4).map((note, index) => {
        const pitchMm = ((designSpeedKmh / 3.6) / note.hz) * 1000;
        const y = 100 + index * 54;
        const totalWidth = pitchMm * scale;
        const grooveWidth = grooveWidthMm * scale;

        return (
          <g key={note.name}>
            <text x="26" y={y + 4} className="diagram-note">{note.name}</text>
            <text x="76" y={y + 4} className="diagram-hz mono">{note.hz.toFixed(1)} Hz</text>
            <rect
              x="164"
              y={y - 12}
              width={totalWidth}
              height="24"
              rx="4"
              className="diagram-pitch-cell"
            />
            <rect
              x="164"
              y={y - 12}
              width={grooveWidth}
              height="24"
              rx="4"
              className="diagram-groove"
            />
            <path d={`M${164 + grooveWidth} ${y - 12}v24`} className="diagram-groove-edge" />
            <text x="494" y={y + 4} textAnchor="end" className="diagram-mm mono">
              {pitchMm.toFixed(1)} mm
            </text>
          </g>
        );
      })}

      <path d="M164 320h75m-75-4v8m75-8v8" className="diagram-dimension" />
      <text x="202" y="342" textAnchor="middle" className="diagram-dimension-label mono">
        {grooveWidthMm} mm width
      </text>
      <text x="310" y="284" className="diagram-footnote">CUT PROFILE</text>
      <path d="M310 296h18v13h76v-13h18" className="diagram-cross-section" />
      <line x1="414" y1="298" x2="414" y2="307" className="diagram-dimension" />
      <text x="423" y="306" className="diagram-dimension-label mono">4 mm depth</text>
      <text x="494" y="342" textAnchor="end" className="diagram-footnote">
        THEORETICAL MODEL · k = 1.0
      </text>
    </svg>
  );
}

function GrooveCrossSection({
  pitchMm,
  widthMm,
  depthMm,
}: {
  pitchMm: number;
  widthMm: number;
  depthMm: number;
}) {
  const xStart = 108;
  const scale = 440 / Math.max(pitchMm, widthMm, 45);
  const pitchPx = pitchMm * scale;
  const widthPx = widthMm * scale;
  const xPitchEnd = xStart + pitchPx;
  const xGrooveEnd = xStart + widthPx;
  const topY = 106;
  const bottomY = 145;
  const grooveCenterX = xStart + widthPx / 2;
  const hasClearGap = pitchMm >= widthMm;

  return (
    <svg
      className="cross-section"
      viewBox="0 0 760 238"
      role="img"
      aria-label={`Groove cross-section: ${pitchMm.toFixed(1)} millimetre repetition distance, ${widthMm.toFixed(1)} millimetre width, ${depthMm.toFixed(0)} millimetre depth.`}
    >
      <defs>
        <marker id="dimension-arrow" markerWidth="7" markerHeight="7" refX="3.5" refY="3.5" orient="auto-start-reverse">
          <path d="M0 0 7 3.5 0 7Z" className="dimension-arrow-fill" />
        </marker>
      </defs>
      <text x="32" y="32" className="cross-kicker">GROOVE CROSS-SECTION</text>
      <text x="728" y="32" textAnchor="end" className="cross-kicker mono">depth = {depthMm.toFixed(0)} mm</text>
      <line
        x1={xStart}
        y1="76"
        x2={xPitchEnd}
        y2="76"
        className="dimension-line"
        markerStart="url(#dimension-arrow)"
        markerEnd="url(#dimension-arrow)"
      />
      <text x={(xStart + xPitchEnd) / 2} y="66" textAnchor="middle" className="dimension-text mono">
        pitch {pitchMm.toFixed(1)} mm
      </text>
      <line x1="70" y1={topY} x2="690" y2={topY} className="road-surface-line" />
      {hasClearGap && (
        <rect
          x={xGrooveEnd}
          y={topY + 2}
          width={Math.max(0, xPitchEnd - xGrooveEnd)}
          height="8"
          rx="2"
          className="clear-gap-bar"
        />
      )}
      <path
        d={`M${xStart} ${topY}V${bottomY}H${xGrooveEnd}V${topY}`}
        className={hasClearGap ? "groove-cut" : "groove-cut groove-cut-invalid"}
      />
      <line
        x1={xStart}
        y1="181"
        x2={xGrooveEnd}
        y2="181"
        className="dimension-line"
        markerStart="url(#dimension-arrow)"
        markerEnd="url(#dimension-arrow)"
      />
      <text
        x={(xStart + xGrooveEnd) / 2}
        y="200"
        textAnchor="middle"
        className="dimension-text mono"
      >
        width {widthMm.toFixed(1)} mm
      </text>
      <line
        x1={grooveCenterX}
        y1={topY + 1}
        x2={grooveCenterX}
        y2={bottomY - 1}
        className="depth-line"
        markerStart="url(#dimension-arrow)"
        markerEnd="url(#dimension-arrow)"
      />
      <text x="728" y="129" textAnchor="end" className="dimension-text mono">
        clear gap
      </text>
      <text x="728" y="149" textAnchor="end" className="dimension-value mono">
        {(pitchMm - widthMm).toFixed(1)} mm
      </text>
      <text x="32" y="225" className="cross-footnote">
        Live client-side calculation · illustrative geometry only
      </text>
    </svg>
  );
}

function App() {
  const [theme, setTheme] = useState<Theme>(storedTheme);
  const [stars, setStars] = useState<number | null>(null);
  const [speedKmh, setSpeedKmh] = useState(60);
  const [widthMm, setWidthMm] = useState(24);
  const [frequencyHz, setFrequencyHz] = useState(PRESETS[0].hz);
  const [activeTab, setActiveTab] = useState<QuickstartTab>("install");
  const [copied, setCopied] = useState<"copied" | "failed" | null>(null);
  const [expandedFigure, setExpandedFigure] = useState<Figure | null>(null);
  const [audioMessage, setAudioMessage] = useState("");

  const pitchMm = useMemo(
    () => ((speedKmh / 3.6) / frequencyHz) * 1000,
    [frequencyHz, speedKmh],
  );
  const gapMm = pitchMm - widthMm;
  const selectedPreset = PRESETS.find((note) => Math.abs(note.hz - frequencyHz) < 0.05);
  const currentQuickstart = QUICKSTART[activeTab];
  const activeStatus =
    pitchMm < 30
      ? "floor"
      : pitchMm < 32
        ? "margin"
        : "ok";

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      window.localStorage.setItem("musical-road-theme", theme);
    } catch {
      // Theme remains usable for this page view when storage is unavailable.
    }
  }, [theme]);

  useEffect(() => {
    const controller = new AbortController();
    fetch(GITHUB_API, {
      headers: { Accept: "application/vnd.github+json" },
      signal: controller.signal,
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error(`GitHub API returned ${response.status}`);
        }
        return response.json() as Promise<{ stargazers_count?: unknown }>;
      })
      .then((repository) => {
        if (
          typeof repository.stargazers_count === "number" &&
          Number.isFinite(repository.stargazers_count) &&
          repository.stargazers_count >= 0
        ) {
          setStars(repository.stargazers_count);
        }
      })
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === "AbortError") {
          return;
        }
        setStars(null);
      });

    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!expandedFigure) {
      return;
    }
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setExpandedFigure(null);
      }
    };
    window.addEventListener("keydown", handleEscape);
    return () => window.removeEventListener("keydown", handleEscape);
  }, [expandedFigure]);

  async function copyCommands() {
    try {
      if (!navigator.clipboard?.writeText) {
        throw new Error("Clipboard access is unavailable in this browser.");
      }
      await navigator.clipboard.writeText(currentQuickstart.code);
      setCopied("copied");
    } catch {
      setCopied("failed");
    }
    window.setTimeout(() => setCopied(null), 2200);
  }

  async function hearNote() {
    setAudioMessage("");
    try {
      const AudioContextConstructor = window.AudioContext;
      if (!AudioContextConstructor) {
        throw new Error("Web Audio is not supported in this browser.");
      }
      const context = new AudioContextConstructor();
      await context.resume();
      const oscillator = context.createOscillator();
      const gain = context.createGain();
      const now = context.currentTime;
      oscillator.type = "sine";
      oscillator.frequency.setValueAtTime(frequencyHz, now);
      gain.gain.setValueAtTime(0, now);
      gain.gain.linearRampToValueAtTime(0.16, now + 0.015);
      gain.gain.setValueAtTime(0.16, now + 0.685);
      gain.gain.linearRampToValueAtTime(0, now + 0.7);
      oscillator.connect(gain);
      gain.connect(context.destination);
      oscillator.start(now);
      oscillator.stop(now + 0.705);
      oscillator.addEventListener("ended", () => {
        void context.close();
      });
    } catch (error) {
      setAudioMessage(
        error instanceof Error ? error.message : "Could not start audio preview.",
      );
    }
  }

  return (
    <>
      <header className="site-nav">
        <div className="nav-inner page-shell">
          <a className="brand" href="#top" aria-label="Audio-to-Musical-Road home">
            <RoadMark />
            <span>Audio-to-Musical-Road</span>
          </a>
          <nav className="nav-links" aria-label="Main navigation">
            <a href="#playground">Playground</a>
            <a href="#pipeline">Pipeline</a>
            <a href="#figures">Figures</a>
            <a href="#quickstart">Quickstart</a>
            <a href="#docs">Docs</a>
          </nav>
          <div className="nav-actions">
            <a
              className="star-pill"
              href={`${REPOSITORY}/stargazers`}
              target="_blank"
              rel="noreferrer"
              aria-label={stars === null ? "Star this project on GitHub" : `${stars.toLocaleString()} GitHub stars`}
            >
              <span className="star-icon" aria-hidden="true">★</span>
              <span>{stars === null ? "Star on GitHub" : `${stars.toLocaleString()} stars`}</span>
            </a>
            <button
              className="theme-toggle"
              onClick={() => setTheme((current) => (current === "dark" ? "light" : "dark"))}
              aria-label={`Switch to ${theme === "dark" ? "Light Drafting" : "Dark CAD Blueprint"} theme`}
              title={theme === "dark" ? "Light Drafting" : "Dark CAD Blueprint"}
              type="button"
            >
              <ThemeIcon theme={theme} />
              <span>{theme === "dark" ? "Dark" : "Light"}</span>
            </button>
            <a className="button button-small button-primary nav-github" href={REPOSITORY} target="_blank" rel="noreferrer">
              View on GitHub <ArrowIcon diagonal />
            </a>
          </div>
        </div>
      </header>

      <main id="top">
        <section className="hero-section page-shell">
          <div className="hero-copy">
            <div className="eyebrow">
              <span className="status-dot" />
              OPEN-SOURCE ENGINEERING WORKBENCH
            </div>
            <h1>Deterministic geometry compiler for musical road proposals.</h1>
            <p className="hero-lede">
              Monophonic audio or a hand-entered melody passes a human confirmation gate
              before SI groove geometry is compiled to SVG, CSV, and proposal-only DXF.
            </p>
            <div className="hero-actions">
              <a className="button button-primary" href="#quickstart">
                Quickstart <ArrowIcon />
              </a>
              <a className="button button-secondary" href={REPOSITORY} target="_blank" rel="noreferrer">
                GitHub <ArrowIcon diagonal />
              </a>
            </div>
            <div className="hero-proof">
              <span><span className="proof-mark">✓</span> Deterministic outputs</span>
              <span><span className="proof-mark">✓</span> Human-reviewed transcription</span>
              <span className="version-mark">v1.1.0</span>
            </div>
          </div>
          <div className="hero-art">
            <div className="art-topline">
              <span>TECHNICAL DETAIL / 01</span>
              <span className="mono">k = 1.0</span>
            </div>
            <HeroDiagram />
            <div className="art-caption">
              <span className="mono">Equal-tempered notes · 24 mm width · 4 mm depth</span>
              <span className="art-live"><i /> MODEL VIEW</span>
            </div>
          </div>
          <div className="hero-safety">
            <span className="safety-glyph" aria-hidden="true">!</span>
            <span>{SAFETY_SHORT}</span>
          </div>
        </section>

        <section className="playground-section section-block" id="playground">
          <div className="page-shell">
            <SectionHeading
              number="01"
              eyebrow="INTERACTIVE MODEL"
              title="Explore the spacing equation."
              description="Adjust the declared speed, groove width, and pitch. This browser-only illustration updates from the same SI relationships in real time."
            />
            <div className="playground-card surface-card">
              <div className="control-column">
                <div className="control-group">
                  <div className="control-heading">
                    <label htmlFor="speed-control">Vehicle speed</label>
                    <output className="control-value mono" htmlFor="speed-control">{speedKmh.toFixed(1)} <small>km/h</small></output>
                  </div>
                  <input
                    id="speed-control"
                    type="range"
                    min="30"
                    max="60"
                    step="0.5"
                    value={speedKmh}
                    onChange={(event) => setSpeedKmh(Number(event.currentTarget.value))}
                    aria-label="Vehicle speed in kilometres per hour"
                  />
                  <div className="range-ends mono"><span>30 km/h</span><span>60 km/h</span></div>
                </div>

                <div className="control-group">
                  <div className="control-heading">
                    <label htmlFor="width-control">Groove width</label>
                    <output className="control-value mono" htmlFor="width-control">{widthMm} <small>mm</small></output>
                  </div>
                  <input
                    id="width-control"
                    type="range"
                    min="10"
                    max="30"
                    step="1"
                    value={widthMm}
                    onChange={(event) => setWidthMm(Number(event.currentTarget.value))}
                    aria-label="Groove width in millimetres"
                  />
                  <div className="range-ends mono"><span>10 mm</span><span>30 mm</span></div>
                </div>

                <div className="control-group note-control">
                  <div className="control-heading">
                    <span className="control-label">Note preset</span>
                    <span className="control-value mono">{formatHzWithNote(frequencyHz)}</span>
                  </div>
                  <div className="preset-list" role="group" aria-label="Musical note presets">
                    {PRESETS.map((note) => (
                      <button
                        className={`preset-pill${selectedPreset?.name === note.name ? " selected" : ""}`}
                        key={note.name}
                        type="button"
                        aria-pressed={selectedPreset?.name === note.name}
                        onClick={() => setFrequencyHz(note.hz)}
                      >
                        <strong>{note.name}</strong>
                        <span className="mono">{note.hz.toFixed(1)}</span>
                      </button>
                    ))}
                  </div>
                  <label className="fine-label" htmlFor="frequency-control">Fine frequency</label>
                  <div className="fine-range-row">
                    <input
                      id="frequency-control"
                      type="range"
                      min="300"
                      max="800"
                      step="0.1"
                      value={frequencyHz}
                      onChange={(event) => setFrequencyHz(Number(event.currentTarget.value))}
                      aria-label="Fine frequency adjustment in hertz"
                    />
                    <output className="fine-output mono" htmlFor="frequency-control">{frequencyHz.toFixed(1)} Hz</output>
                  </div>
                </div>

                <button className="button button-primary hear-button" onClick={() => void hearNote()} type="button">
                  <span className="audio-wave" aria-hidden="true"><i /><i /><i /><i /><i /></span>
                  Hear Note
                </button>
                <p className="audio-feedback" aria-live="polite">{audioMessage}</p>
              </div>

              <div className="model-column">
                <div className="model-header">
                  <div>
                    <span className="panel-kicker">LIVE CALCULATION</span>
                    <h3>{formatHzWithNote(frequencyHz)}</h3>
                  </div>
                  <span className={`status-badge status-${activeStatus}`} role="status" aria-live="polite">
                    {activeStatus === "ok"
                      ? "OK · ≥ 30.0 mm"
                      : activeStatus === "margin"
                        ? "MARGIN · Near 30 mm"
                        : "BELOW 30 mm FLOOR"}
                  </span>
                </div>
                <div className="equation-row">
                  <div className="equation-chip">
                    <span className="equation-label">REPETITION DISTANCE</span>
                    <span className="equation-value mono">{pitchMm.toFixed(2)} <small>mm</small></span>
                    <code>v ÷ f</code>
                  </div>
                  <div className="equation-chip">
                    <span className="equation-label">CLEAR GAP</span>
                    <span className={`equation-value mono${gapMm <= 0 ? " value-invalid" : ""}`}>{gapMm.toFixed(2)} <small>mm</small></span>
                    <code>pitch − width</code>
                  </div>
                </div>
                <GrooveCrossSection pitchMm={pitchMm} widthMm={widthMm} depthMm={4} />
                <div className="formula-note">
                  <span className="formula-dot" />
                  <span className="mono">v = {speedKmh.toFixed(1)} / 3.6 = {(speedKmh / 3.6).toFixed(3)} m/s</span>
                  <span className="formula-separator">·</span>
                  <span className="mono">pitch = (v / {frequencyHz.toFixed(1)}) × 1000</span>
                </div>
                {gapMm <= 0 && (
                  <p className="infeasible-note" role="alert">
                    Groove width meets or exceeds the repetition distance; the clear gap is not positive.
                  </p>
                )}
              </div>
            </div>
            <p className="section-footnote">Illustrative client-side calculation. It does not compile geometry or assess real-world road suitability.</p>
          </div>
        </section>

        <section className="pipeline-section section-block" id="pipeline">
          <div className="page-shell">
            <SectionHeading
              number="02"
              eyebrow="FROM MELODY TO LAYOUT"
              title="A deliberate, gated pipeline."
              description="Each stage preserves provenance and keeps transcription review separate from deterministic layout generation."
            />
            <div className="pipeline-rail">
              {[
                ["01", "Ingest", "Load audio or a manual melody."],
                ["02", "Transcribe · pYIN", "Detect candidate pitches and rests."],
                ["03", "Human gate", "Review and explicitly confirm notes."],
                ["04", "Compile · SI", "Check constraints and build chainage."],
                ["05", "SVG · CSV · DXF", "Export proposals with provenance."],
              ].map(([number, title, subtitle], index) => (
                <article className="pipeline-step" key={number}>
                  <div className="pipeline-step-top">
                    <span className="step-number mono">{number}</span>
                    {index < 4 && <span className="step-connector" aria-hidden="true" />}
                  </div>
                  <h3>{title}</h3>
                  <p>{subtitle}</p>
                </article>
              ))}
            </div>
            <div className="pipeline-note">
              <span className="gate-icon" aria-hidden="true">↳</span>
              <span>Transcribed notes remain candidates until a person confirms them. Proposal DXF export has a separate acknowledgment gate.</span>
            </div>
          </div>
        </section>

        <section className="figures-section section-block" id="figures">
          <div className="page-shell">
            <SectionHeading
              number="03"
              eyebrow="MEASURED CHECKS & FIGURES"
              title="Reproducible by design."
              description="A small set of verified checks from this repository and figures generated from its current model."
            />
            <div className="metrics-grid">
              <MetricCard value="470" unit="passed" label="Python tests" detail="Full test suite" />
              <MetricCard value="4" unit="passed" label="Reference tests" detail="Frozen invariants" />
              <MetricCard value="9" unit="passed" label="Playwright E2E" detail="Workbench flows" />
              <MetricCard value="60" unit="km/h" label="Reference design speed" detail="SHA-256 · 97002a58eea1" />
            </div>
            <div className="figure-heading">
              <div>
                <span className="panel-kicker">ENGINEERING FIGURES</span>
                <h3>Model outputs, not field measurements.</h3>
              </div>
              <span className="figure-meta mono">SVG + PNG · 160 DPI</span>
            </div>
            <div className="figure-grid">
              {FIGURES.map((figure, index) => (
                <button className="figure-card" key={figure.file} onClick={() => setExpandedFigure(figure)} type="button">
                  <span className="figure-image-wrap">
                    <img
                      src={`${import.meta.env.BASE_URL}figures/${figure.file}`}
                      alt={figure.alt}
                      loading={index === 0 ? "eager" : "lazy"}
                    />
                    <span className="expand-hint" aria-hidden="true">↗</span>
                  </span>
                  <span className="figure-card-copy">
                    <span className="figure-index mono">FIG. 0{index + 1}</span>
                    <span className="figure-title">{figure.title}</span>
                    <span className="figure-caption mono">{figure.caption}</span>
                  </span>
                </button>
              ))}
            </div>
          </div>
        </section>

        <section className="quickstart-section section-block" id="quickstart">
          <div className="page-shell quickstart-layout">
            <div className="quickstart-intro">
              <SectionHeading
                number="04"
                eyebrow="GET STARTED"
                title="Run it locally."
                description="Install the optional web extra, start the local API, and run the workbench client."
              />
              <p className="quickstart-aside">
                The CLI and workbench run locally. Transcription is a reviewable candidate, never an automatic compile input.
              </p>
            </div>
            <div className="code-card surface-card">
              <div className="code-tabs" role="tablist" aria-label="Quickstart command groups">
                {(Object.entries(QUICKSTART) as [QuickstartTab, (typeof QUICKSTART)[QuickstartTab]][]).map(([key, tab]) => (
                  <button
                    id={`tab-${key}`}
                    key={key}
                    role="tab"
                    type="button"
                    aria-selected={activeTab === key}
                    aria-controls="quickstart-panel"
                    onClick={() => {
                      setActiveTab(key);
                      setCopied(null);
                    }}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>
              <div
                id="quickstart-panel"
                className="code-panel"
                role="tabpanel"
                aria-labelledby={`tab-${activeTab}`}
              >
                <div className="code-panel-head">
                  <span>{currentQuickstart.title}</span>
                  <button className="copy-button" onClick={() => void copyCommands()} type="button">
                    {copied === "copied" ? "Copied" : copied === "failed" ? "Copy unavailable" : "Copy"}
                    <CopyIcon />
                  </button>
                </div>
                <pre><code>{currentQuickstart.code}</code></pre>
              </div>
            </div>
          </div>
        </section>

        <section className="docs-section section-block" id="docs">
          <div className="page-shell docs-row">
            <div>
              <span className="panel-kicker">PROJECT DOCUMENTATION</span>
              <h2>Read the source of truth.</h2>
            </div>
            <div className="docs-links">
              {[
                ["Architecture", "ARCHITECTURE.md"],
                ["Specification", "SPEC.md"],
                ["Security boundary", "SECURITY.md"],
                ["README", "README.md"],
              ].map(([label, file]) => (
                <a href={`${REPOSITORY}/blob/main/${file}`} target="_blank" rel="noreferrer" key={file}>
                  {label} <ArrowIcon diagonal />
                </a>
              ))}
              <a href={`${REPOSITORY}/releases`} target="_blank" rel="noreferrer">
                Releases <ArrowIcon diagonal />
              </a>
            </div>
          </div>
        </section>
      </main>

      <footer className="site-footer">
        <div className="page-shell">
          <div className="footer-safety">
            <span className="footer-safety-mark" aria-hidden="true">!</span>
            <p>{SAFETY_FULL}</p>
          </div>
          <div className="footer-bottom">
            <a className="footer-brand" href="#top"><RoadMark /><span>Audio-to-Musical-Road</span></a>
            <span>Local, deterministic, theoretical.</span>
            <a href={REPOSITORY} target="_blank" rel="noreferrer">GitHub <ArrowIcon diagonal /></a>
          </div>
        </div>
      </footer>

      {expandedFigure && (
        <div className="lightbox" role="presentation" onMouseDown={() => setExpandedFigure(null)}>
          <div
            className="lightbox-panel"
            role="dialog"
            aria-modal="true"
            aria-label={expandedFigure.title}
            onMouseDown={(event) => event.stopPropagation()}
          >
            <div className="lightbox-header">
              <div>
                <span className="panel-kicker">THEORETICAL FIGURE</span>
                <h2>{expandedFigure.title}</h2>
              </div>
              <button
                className="lightbox-close"
                onClick={() => setExpandedFigure(null)}
                type="button"
                aria-label="Close figure"
              >
                ×
              </button>
            </div>
            <img
              src={`${import.meta.env.BASE_URL}figures/${expandedFigure.file}`}
              alt={expandedFigure.alt}
            />
            <p>{expandedFigure.caption} {SAFETY_SHORT}</p>
          </div>
        </div>
      )}
    </>
  );
}

function SectionHeading({
  number,
  eyebrow,
  title,
  description,
}: {
  number: string;
  eyebrow: string;
  title: string;
  description: string;
}) {
  return (
    <div className="section-heading">
      <div className="section-index mono">{number}</div>
      <div className="section-heading-copy">
        <span className="panel-kicker">{eyebrow}</span>
        <h2>{title}</h2>
        <p>{description}</p>
      </div>
    </div>
  );
}

function MetricCard({
  value,
  unit,
  label,
  detail,
}: {
  value: string;
  unit: string;
  label: string;
  detail: string;
}) {
  return (
    <article className="metric-card surface-card">
      <div className="metric-value mono">
        {value}<span>{unit}</span>
      </div>
      <h3>{label}</h3>
      <p className="mono">{detail}</p>
    </article>
  );
}

function CopyIcon() {
  return (
    <svg aria-hidden="true" viewBox="0 0 18 18" fill="none" className="icon">
      <rect x="6" y="6" width="9" height="10" rx="1.5" />
      <path d="M12 6V3.5A1.5 1.5 0 0 0 10.5 2h-7A1.5 1.5 0 0 0 2 3.5v8A1.5 1.5 0 0 0 3.5 13H6" />
    </svg>
  );
}

export default App;
