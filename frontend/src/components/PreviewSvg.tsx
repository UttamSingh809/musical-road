import { Maximize, RotateCcw, ZoomIn, ZoomOut } from "lucide-react";
import { useEffect, useRef, useState, type PointerEvent } from "react";

const MIN_SCALE = 0.2;
const MAX_SCALE = 4;

interface View {
  x: number;
  y: number;
  k: number;
}

const IDENTITY: View = { x: 0, y: 0, k: 1 };

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

export function PreviewSvg({ svg }: { svg: string | null }) {
  const [view, setView] = useState<View>(IDENTITY);
  const drag = useRef<{
    startX: number;
    startY: number;
    originX: number;
    originY: number;
  } | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setView(IDENTITY);
  }, [svg]);

  useEffect(() => {
    const element = containerRef.current;
    if (element === null) {
      return;
    }
    const onWheel = (event: WheelEvent) => {
      event.preventDefault();
      const factor = event.deltaY < 0 ? 1.15 : 1 / 1.15;
      setView((current) => ({
        ...current,
        k: clamp(current.k * factor, MIN_SCALE, MAX_SCALE),
      }));
    };
    element.addEventListener("wheel", onWheel, { passive: false });
    return () => element.removeEventListener("wheel", onWheel);
  }, []);

  const handlePointerDown = (event: PointerEvent<HTMLDivElement>) => {
    if (svg === null) {
      return;
    }
    drag.current = {
      startX: event.clientX,
      startY: event.clientY,
      originX: view.x,
      originY: view.y,
    };
    event.currentTarget.setPointerCapture(event.pointerId);
  };

  const handlePointerMove = (event: PointerEvent<HTMLDivElement>) => {
    if (drag.current === null) {
      return;
    }
    const state = drag.current;
    setView((current) => ({
      ...current,
      x: state.originX + event.clientX - state.startX,
      y: state.originY + event.clientY - state.startY,
    }));
  };

  const endDrag = (event: PointerEvent<HTMLDivElement>) => {
    drag.current = null;
    event.currentTarget.releasePointerCapture(event.pointerId);
  };

  return (
    <div className="preview-shell">
      <div className="preview-toolbar">
        <span className="preview-hint">Drag to pan · Scroll to zoom</span>
        <div className="preview-actions">
          <button
            type="button"
            className="icon-button"
            onClick={() => setView((current) => ({ ...current, k: clamp(current.k * 1.2, MIN_SCALE, MAX_SCALE) }))}
            aria-label="Zoom in"
            title="Zoom in"
          >
            <ZoomIn size={15} aria-hidden="true" />
          </button>
          <button
            type="button"
            className="icon-button"
            onClick={() => setView((current) => ({ ...current, k: clamp(current.k / 1.2, MIN_SCALE, MAX_SCALE) }))}
            aria-label="Zoom out"
            title="Zoom out"
          >
            <ZoomOut size={15} aria-hidden="true" />
          </button>
          <button
            type="button"
            className="icon-button"
            onClick={() => setView(IDENTITY)}
            aria-label="Reset view"
            title="Reset view"
          >
            <RotateCcw size={15} aria-hidden="true" />
          </button>
          <button
            type="button"
            className="icon-button"
            onClick={() => setView({ ...IDENTITY, k: 1.5 })}
            aria-label="Fit preview"
            title="Fit preview"
          >
            <Maximize size={15} aria-hidden="true" />
          </button>
        </div>
      </div>

      {svg === null ? (
        <div className="preview-empty">
          <p>No SVG preview is available. Compile a proposal to generate one.</p>
        </div>
      ) : (
        <div
          ref={containerRef}
          className="preview-canvas"
          style={{ touchAction: "none" }}
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={endDrag}
          onPointerCancel={endDrag}
        >
          <div
            className="preview-inner"
            style={{
              transform: `translate(${view.x}px, ${view.y}px) scale(${view.k})`,
            }}
            dangerouslySetInnerHTML={{ __html: svg }}
          />
        </div>
      )}

      <div className="preview-footer">
        <span className="mono">Zoom {Math.round(view.k * 100)}%</span>
        <span className="preview-safety">
          Proposal review medium — not for construction.
        </span>
      </div>
    </div>
  );
}