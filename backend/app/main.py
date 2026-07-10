from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# ── Config ──
MAX_UPLOAD_SIZE = 2 * 1024 * 1024 * 1024  # 2GB
CHUNK_SIZE = 5 * 1024 * 1024  # 5MB per chunk
CHUNKED_UPLOAD_THRESHOLD = 20 * 1024 * 1024  # 20MB — files above this use chunked upload

from app.routers import upload, clips, stats, platforms, processing, auth, subscription

app = FastAPI(
    title="Cliplynne API",
    description="AI-powered clipping backend for Cliplynne",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router, prefix="/api", tags=["upload"])
app.include_router(clips.router, prefix="/api", tags=["clips"])
app.include_router(stats.router, prefix="/api", tags=["stats"])
app.include_router(platforms.router, prefix="/api", tags=["platforms"])
app.include_router(processing.router, prefix="/api", tags=["processing"])
app.include_router(auth.router, prefix="/api", tags=["auth"])
app.include_router(subscription.router, prefix="/api", tags=["subscription"])


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "cliplynne-api", "version": "0.2.0"}