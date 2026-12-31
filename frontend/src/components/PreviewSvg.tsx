import { useEffect, useRef, useState, type PointerEvent } from "react";

const ZOOM_LEVELS = [1, 5, 12] as const;
const SVG_WIDTH = 1200;
const ROAD_LEFT = 48;
const ROAD_WIDTH = 1104;
const ROAD_TOP = 166;
const ROAD_BOTTOM = 256;
const ROAD_CENTER = 210 / 360;

type ZoomLevel = (typeof ZOOM_LEVELS)[number];

interface PreviewSvgProps {
  svg: string | null;
  resetKey?: string | null;
  playheadProgress?: number | null;
}

export function PreviewSvg({
  svg,
  resetKey = null,
  playheadProgress = null,
}: PreviewSvgProps) {
  const [zoom, setZoom] = useState<ZoomLevel>(1);
  const drag = useRef<{
    startX: number;
    startY: number;
    originX: number;
    originY: number;
  } | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setZoom(1);
  }, [resetKey, svg]);

  useEffect(() => {
    const element = containerRef.current;
    if (element === null) return;
    const frame = window.requestAnimationFrame(() => {
      element.scrollLeft = 0;
      element.scrollTop =
        zoom === 1
          ? 0
          : Math.max(0, element.scrollHeight * ROAD_CENTER - element.clientHeight / 2);
    });
    return () => window.cancelAnimationFrame(frame);
  }, [resetKey, svg, zoom]);

  const handlePointerDown = (event: PointerEvent<HTMLDivElement>) => {
    if (svg === null || zoom === 1 || event.target instanceof HTMLButtonElement) return;
    drag.current = {
      startX: event.clientX,
      startY: event.clientY,
      originX: event.currentTarget.scrollLeft,
      originY: event.currentTarget.scrollTop,
    };
    event.currentTarget.setPointerCapture(event.pointerId);
  };

  const handlePointerMove = (event: PointerEvent<HTMLDivElement>) => {
    if (drag.current === null) return;
    event.currentTarget.scrollLeft =
      drag.current.originX - (event.clientX - drag.current.startX);
    event.currentTarget.scrollTop =
      drag.current.originY - (event.clientY - drag.current.startY);
  };

  const endDrag = (event: PointerEvent<HTMLDivElement>) => {
    drag.current = null;
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
  };

  const playheadX =
    playheadProgress === null
      ? null
      : ROAD_LEFT + Math.max(0, Math.min(1, playheadProgress)) * ROAD_WIDTH;

  return (
    <div className="preview-shell">
      <div className="preview-toolbar">
        <span className="preview-hint">Road-strip zoom</span>
        <div className="zoom-control" role="group" aria-label="Road-strip zoom">
          {ZOOM_LEVELS.map((level) => (
            <button
              key={level}
              type="button"
              className="zoom-option"
              aria-pressed={zoom === level}
              aria-label={`Zoom ${level}×`}
              onClick={() => setZoom(level)}
            >
              {level}×
            </button>
          ))}
        </div>
      </div>

      {svg === null ? (
        <div className="preview-empty">
          <p>No SVG preview is available. Compile a proposal to generate one.</p>
        </div>
      ) : (
        <div
          ref={containerRef}
          className={`preview-canvas${zoom > 1 ? " preview-canvas-zoomed" : ""}`}
          style={{ touchAction: zoom > 1 ? "none" : "auto" }}
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={endDrag}
          onPointerCancel={endDrag}
        >
          <div className="preview-inner" style={{ width: `${zoom * 100}%` }}>
            <div className="preview-svg-content" dangerouslySetInnerHTML={{ __html: svg }} />
            {playheadX !== null && (
              <svg
                className="preview-playhead-overlay"
                viewBox={`0 0 ${SVG_WIDTH} 360`}
                preserveAspectRatio="none"
                aria-hidden="true"
              >
                <line
                  className="preview-playhead"
                  x1={playheadX}
                  y1={ROAD_TOP}
                  x2={playheadX}
                  y2={ROAD_BOTTOM}
                />
              </svg>
            )}
          </div>
        </div>
      )}

      <div className="preview-footer">
        <span className="mono">Zoom {zoom}×</span>
        <span className="preview-safety">Proposal review medium — not for construction.</span>
      </div>
    </div>
  );
}
