const NOTE_NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"];

export function hzToNoteLabel(hz: number): string {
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

export function formatHzWithNote(hz: number): string {
  return `${Number.isFinite(hz) ? hz.toFixed(1) : "—"} Hz · ${hzToNoteLabel(hz)}`;
}
