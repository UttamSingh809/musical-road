export interface PreviewEvent {
  pitch_hz: number;
  start_time_s: number;
  duration_s: number;
}

export interface PreviewStopHandle {
  stop: () => void;
}

export type PreviewResult =
  | { handle: PreviewStopHandle; error?: never }
  | { handle?: never; error: string };

export async function playMelodyEvents(
  events: PreviewEvent[],
  options: {
    onNoteChange?: (index: number | null) => void;
    onProgress?: (timeS: number | null) => void;
    onPlaybackEnd?: () => void;
    playbackRate?: number;
  } = {},
): Promise<PreviewResult> {
  const playbackRate = options.playbackRate ?? 1;
  if (!Number.isFinite(playbackRate) || playbackRate <= 0) {
    return { error: "Playback rate must be a finite positive number." };
  }
  if (typeof window === "undefined" || typeof window.AudioContext !== "function") {
    return { error: "Web Audio is unavailable in this browser." };
  }

  try {
    const context = new window.AudioContext();
    if (context.state === "suspended") {
      await context.resume();
    }

    const oscillators: OscillatorNode[] = [];
    const timers: number[] = [];
    let stopped = false;
    let animationFrame: number | null = null;
    let baseTime = 0;

    const stop = () => {
      if (stopped) return;
      stopped = true;
      timers.forEach((timer) => window.clearTimeout(timer));
      if (animationFrame !== null) {
        window.cancelAnimationFrame(animationFrame);
        animationFrame = null;
      }
      oscillators.forEach((oscillator) => {
        try {
          oscillator.stop();
        } catch {
          // The oscillator may already have completed.
        }
      });
      options.onNoteChange?.(null);
      options.onProgress?.(null);
      void context.close();
    };

    const reportProgress = () => {
      if (stopped) return;
      options.onProgress?.(Math.max(0, context.currentTime - baseTime) * playbackRate);
      animationFrame = window.requestAnimationFrame(reportProgress);
    };

    baseTime = context.currentTime + 0.05;
    options.onProgress?.(0);
    animationFrame = window.requestAnimationFrame(reportProgress);
    let totalDurationS = 0;

    events.forEach((event, index) => {
      if (!Number.isFinite(event.pitch_hz) || event.pitch_hz <= 0) return;
      const startOffsetS = Math.max(0, event.start_time_s / playbackRate);
      const durationS = Math.max(0.01, event.duration_s / playbackRate);
      const oscillator = context.createOscillator();
      const gain = context.createGain();
      const startTime = baseTime + startOffsetS;
      const endTime = startTime + durationS;
      const fadeDurationS = Math.min(0.015, durationS / 3);

      oscillator.type = "sine";
      oscillator.frequency.setValueAtTime(event.pitch_hz * playbackRate, startTime);
      gain.gain.setValueAtTime(0.0001, startTime);
      gain.gain.linearRampToValueAtTime(0.18, startTime + fadeDurationS);
      gain.gain.setValueAtTime(0.18, Math.max(startTime + fadeDurationS, endTime - fadeDurationS));
      gain.gain.linearRampToValueAtTime(0.0001, endTime);

      oscillator.connect(gain);
      gain.connect(context.destination);
      oscillator.start(startTime);
      oscillator.stop(endTime);
      oscillators.push(oscillator);

      timers.push(
        window.setTimeout(() => {
          if (!stopped) options.onNoteChange?.(index);
        }, Math.round(startOffsetS * 1000)),
      );

      timers.push(
        window.setTimeout(() => {
          if (!stopped) options.onNoteChange?.(null);
        }, Math.round((startOffsetS + durationS) * 1000)),
      );

      totalDurationS = Math.max(totalDurationS, startOffsetS + durationS);
    });

    timers.push(
      window.setTimeout(() => {
        stop();
        options.onPlaybackEnd?.();
      }, Math.round((totalDurationS + 0.05) * 1000)),
    );

    return { handle: { stop } };
  } catch {
    return { error: "Web Audio could not start. Check browser audio permissions." };
  }
}
