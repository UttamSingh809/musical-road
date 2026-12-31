# Audio-to-Musical-Road Frontend

Vite + React + TypeScript workbench for the Audio-to-Musical-Road backend API.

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

## End-to-end tests

From the repository root:

```bash
uv sync --extra web
cd frontend
npx playwright install chromium
npm run test:e2e
```

The Playwright configuration starts both the local backend and Vite server:

- backend: `uv run road serve --host 127.0.0.1 --port 8000`
- frontend: `npm run dev -- --host 127.0.0.1`

## Safety boundary

Every output is a theoretical proposal — not a construction specification. Requires professional civil, traffic, acoustics, and safety engineering review. No construction authorization or installation guidance is provided.