# Audio-to-Musical-Road Frontend

Vite + React + TypeScript local workbench for the M11 backend API.

## Setup

```bash
cd frontend
npm install
```

## Development

Start the backend (from repository root):

```bash
uv run uvicorn audio_musical_road.web.app:app --port 8000
```

Start the frontend:

```bash
npm run dev
```

The Vite dev server runs on `http://localhost:5173` and proxies `/api` to `http://127.0.0.1:8000`.

## Environment

- `VITE_API_BASE` (optional): override the API base URL. Defaults to same origin (proxy in dev).

## Build

```bash
npm run typecheck
npm run build
```

Output is written to `frontend/dist/` (gitignored).

## Safety boundary

Every output is a theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review. No construction authorization or installation guidance is provided.