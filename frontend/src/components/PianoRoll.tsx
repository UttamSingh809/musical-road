import { useId } from "react";

import { formatHzWithNote } from "../lib/notes";
import type { CandidateEvent } from "../types";

const WIDTH = 720;
const HEIGHT = 136;
const LEFT = 42;
const RIGHT = WIDTH - 12;
const TOP = 20;
const BOTTOM = 106;

interface PianoRollProps {
  events: CandidateEvent[];
  speedKmh: number;
  activeNoteIndex?: number | null;
}

export function PianoRoll({
  events,
  speedKmh,
  activeNoteIndex = null,
}: PianoRollProps) {
  const titleId = `piano-roll-title-${useId().replaceAll(":", "")}`;
  const limitHz = (speedKmh / 3.6) / 0.03;
  const endTimeS = Math.max(
    0.5,
    ...events.map((event) => event.start_time_s + event.duration_s),
  );
  const pitchesHz = [...events.map((event) => event.pitch_hz), limitHz]
    .filter((pitchHz) => Number.isFinite(pitchHz) && pitchHz > 0);
  const minimumHz = Math.min(...pitchesHz) * 0.8;
  const maximumHz = Math.max(...pitchesHz) * 1.2;
  const minimumLogHz = Math.log2(minimumHz);
  const maximumLogHz = Math.log2(maximumHz);
  const plotWidth = RIGHT - LEFT;
  const plotHeight = BOTTOM - TOP;
  const xForTime = (timeS: number) => LEFT + (timeS / endTimeS) * plotWidth;
  const yForPitch = (pitchHz: number) =>
    BOTTOM -
    ((Math.log2(pitchHz) - minimumLogHz) / (maximumLogHz - minimumLogHz)) * plotHeight;
  const limitY = yForPitch(limitHz);
  const limitLabelY = Math.max(TOP + 10, limitY - 5);

  return (
    <svg
      className="piano-roll"
      viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
      role="img"
      aria-labelledby={titleId}
      preserveAspectRatio="none"
    >
      <title id={titleId}>Melody pitch over time and 30 mm repetition-distance limit</title>
      <line
        className="piano-axis"
        x1={LEFT}
        y1={TOP}
        x2={LEFT}
        y2={BOTTOM}
      />
      <line
        className="piano-axis"
        x1={LEFT}
        y1={BOTTOM}
        x2={RIGHT}
        y2={BOTTOM}
      />
      <text className="piano-axis-label" x={LEFT} y={HEIGHT - 3}>
        0 s
      </text>
      <text className="piano-axis-label" x={RIGHT} y={HEIGHT - 3} textAnchor="end">
        {endTimeS.toFixed(1)} s
      </text>
      <text
        className="piano-axis-label"
        x={12}
        y={(TOP + BOTTOM) / 2}
        textAnchor="middle"
        transform={`rotate(-90 12 ${(TOP + BOTTOM) / 2})`}
      >
        Pitch · log Hz
      </text>
      <line
        className="piano-ceiling-line"
        x1={LEFT}
        y1={limitY}
        x2={RIGHT}
        y2={limitY}
      />
      <text className="piano-ceiling-label" x={RIGHT} y={limitLabelY} textAnchor="end">
        30 mm limit · {Math.round(limitHz)} Hz @ {speedKmh} km/h
      </text>
      {events.map((event, index) => {
        const startX = xForTime(event.start_time_s);
        const endX = xForTime(event.start_time_s + event.duration_s);
        const repetitionDistanceMm = (speedKmh / 3.6 / event.pitch_hz) * 1000;
        const constraint =
          event.pitch_hz > limitHz
            ? "violation"
            : repetitionDistanceMm <= 32
              ? "warning"
              : "normal";
        const isActive = activeNoteIndex === index;

        return (
          <rect
            key={event.id}
            className={`piano-note-bar piano-note-bar--${constraint}${isActive ? " is-active" : ""}`}
            data-constraint={constraint}
            x={startX}
            y={yForPitch(event.pitch_hz) - 4}
            width={Math.max(2, endX - startX)}
            height={8}
            rx={1}
          >
            <title>
              {formatHzWithNote(event.pitch_hz)} · {event.start_time_s.toFixed(2)}–{(
                event.start_time_s + event.duration_s
              ).toFixed(2)} s
            </title>
          </rect>
        );
      })}
    </svg>
  );
}
