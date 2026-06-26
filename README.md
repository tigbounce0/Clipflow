# Cliplynne

An AI-powered editing app that automatically extracts the best moments from TikTok, Instagram, and Facebook live streams and turns them into polished, platform-ready short clips.

## Architecture

```
cliplynne/
├── frontend/       # Vite + React (TypeScript)
├── backend/        # Python FastAPI
├── shared/         # Shared types/schemas
└── scripts/        # Dev/build utilities
```

## Quick Start

### Prerequisites
- Node.js 18+
- Python 3.10+
- pip

### Setup

```bash
# Frontend
cd frontend && npm install && npm run dev

# Backend (separate terminal)
cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload
```

## Development

Both servers support hot-reload. The frontend runs on port 5173 (Vite default), the backend on port 8000.