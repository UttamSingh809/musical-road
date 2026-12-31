export interface Inspection {
  duration_s: number;
  original_sample_rate_hz: number;
  original_channels: number;
  canonical_sample_rate_hz: number;
  clipped: boolean;
  silence_ranges_s: Array<[number, number]>;
  sha256: string;
  unvoiced_frame_count: number;
  short_note_rejection_count: number;
  warnings: string[];
  estimator_name: string;
  estimator_version: string;
  hop_length: number;
  min_note_duration_s: number;
  audio_file: string;
}

export interface CandidateEvent {
  id: string;
  source: string;
  pitch_hz: number;
  midi_note: number | null;
  start_time_s: number;
  duration_s: number;
  confidence: number;
  voicing_flag: boolean;
  edited_by_user: boolean;
}

export interface CandidateMelody {
  schema_version: string;
  melody_id: string;
  source: string;
  events: CandidateEvent[];
  preprocessing_log: unknown[];
}

export interface TranscribeResponse {
  run_id: string;
  candidate_melody: CandidateMelody;
  inspection: Inspection;
  unvoiced_frame_count: number;
  short_note_rejection_count: number;
  warnings: string[];
  status: "unconfirmed";
  estimator_name: string;
  hop_length: number;
  min_note_duration_s: number;
  audio_file: string;
}

export interface ConfirmResponse {
  run_id: string;
  candidate_hash: string;
  melody_hash: string;
  confirmed_utc: string;
  confirmer: string;
  review_summary: string;
  status: "confirmed";
}

export interface AdvisorNote {
  event_id: string;
  pitch_hz: number;
  repetition_distance_mm: number;
  status: "violation" | "warning" | "ok";
}

export interface AdvisorResponse {
  speed_kmh: number;
  feasible: boolean;
  notes: AdvisorNote[];
  max_pitch_hz: number;
  min_repetition_distance_mm: number;
  speed_violation: string | null;
  suggested_semitone_shift: number | null;
  suggested_speed_kmh: number | null;
  safety_notice: string;
}

export interface TransposeResponse {
  run_id: string;
  candidate_melody: CandidateMelody;
  status: "unconfirmed";
  safety_notice: string;
}

export interface CompileResponse {
  run_id: string;
  project_hash: string;
  speed_kmh: number;
  event_count: number;
  total_length_m: number;
  hard_failures: number;
  warnings: string[];
  artifacts: string[];
  safety_notice: string;
  source_kind: "manual" | "transcribed";
  confirmed: boolean;
  preserve_rests: boolean;
}

export interface ReproduceResponse {
  run_id: string;
  matched: boolean;
  expected_hash: string;
  actual_hash: string;
  details: string;
  mismatched_links: string[];
}

export interface DxfExportResponse {
  run_id: string;
  artifact_name: string;
  layer_prefix_note: string;
  safety_notice: string;
  sha256: string;
  reviewer: string;
  acknowledged_utc: string;
}

export interface ApiErrorBody {
  detail: string;
  error?: string;
}

export type Stage = 1 | 2 | 3 | 4;

export interface WorkbenchState {
  runId: string | null;
  candidate: CandidateMelody | null;
  inspection: Inspection | null;
  confirmed: ConfirmResponse | null;
  compile: CompileResponse | null;
  svg: string | null;
  reproduce: ReproduceResponse | null;
  dxf: DxfExportResponse | null;
}

export interface ApiFailure {
  status: number;
  message: string;
}