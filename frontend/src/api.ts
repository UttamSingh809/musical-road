import type {
  ApiErrorBody,
  AdvisorResponse,
  CandidateMelody,
  CompileResponse,
  ConfirmResponse,
  DxfExportResponse,
  ReproduceResponse,
  TranscribeResponse,
  TransposeResponse,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, init);
  if (!response.ok) {
    let message = `HTTP ${response.status}`;
    try {
      const body = (await response.json()) as ApiErrorBody;
      if (typeof body.detail === "string" && body.detail.length > 0) {
        message = body.detail;
      }
    } catch {
      // Keep the HTTP status when the body is not JSON.
    }
    throw new ApiError(response.status, message);
  }
  return (await response.json()) as T;
}

function postJson<T>(path: string, payload: unknown): Promise<T> {
  return request<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export const api = {
  health: () => request<unknown>("/api/health"),

  transcribe: (input: {
    file: File;
    estimator: string;
    hop_length: number;
    min_note_duration_s: number;
  }): Promise<TranscribeResponse> => {
    const form = new FormData();
    form.append("file", input.file);
    form.append("estimator", input.estimator);
    form.append("hop_length", String(input.hop_length));
    form.append("min_note_duration_s", String(input.min_note_duration_s));
    return request<TranscribeResponse>("/api/transcribe", { method: "POST", body: form });
  },

  confirm: (payload: {
    run_id: string;
    confirmer: string;
    review_summary: string;
  }): Promise<ConfirmResponse> =>
    postJson<ConfirmResponse>("/api/melody/confirm", payload),

  advise: (payload:
    | { run_id: string; speed_kmh: number }
    | { melody: CandidateMelody; speed_kmh: number }): Promise<AdvisorResponse> =>
    postJson<AdvisorResponse>("/api/advise", payload),

  transpose: (payload: { run_id: string; semitones: number }): Promise<TransposeResponse> =>
    postJson<TransposeResponse>("/api/melody/transpose", payload),

  compile: (payload:
    | {
        run_id: string;
        speed_kmh: number;
        width_mm: number;
        depth_mm: number;
        preserve_rests: boolean;
      }
    | {
        melody: CandidateMelody;
        speed_kmh: number;
        width_mm: number;
        depth_mm: number;
        preserve_rests: boolean;
      }): Promise<CompileResponse> => postJson<CompileResponse>("/api/compile", payload),

  reproduce: (run_id: string): Promise<ReproduceResponse> =>
    postJson<ReproduceResponse>("/api/reproduce", { run_id }),

  exportDxf: (payload: {
    run_id: string;
    reviewer: string;
    acknowledgment_text: string;
  }): Promise<DxfExportResponse> => postJson<DxfExportResponse>("/api/export/dxf", payload),
};

export function artifactUrl(runId: string, filename: string): string {
  return `${API_BASE}/api/runs/${encodeURIComponent(runId)}/artifacts/${encodeURIComponent(
    filename,
  )}`;
}

export async function fetchSvg(runId: string): Promise<string> {
  const response = await fetch(artifactUrl(runId, "preview.svg"));
  if (!response.ok) {
    throw new Error(`preview.svg returned HTTP ${response.status}`);
  }
  return response.text();
}