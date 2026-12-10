"""FastAPI 入口。

启动：uvicorn app.main:app --reload --port 8000
生产切库：DATABASE_URL=postgresql+psycopg://user:pwd@host:5432/db
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import init_db
from .routers import auth, meta, platforms, projects, sub_projects


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if settings.seed_on_startup:
        from .seed import seed_if_empty

        seed_if_empty()
    yield


app = FastAPI(
    title="项目管理系统 API",
    version="0.1.0",
    description="骨架用真列 + 页面用 JSON 快照；非创建者写入返回 403。",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(meta.router)
app.include_router(platforms.router)
app.include_router(projects.router)
app.include_router(sub_projects.router)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "database": settings.database_url.split("://")[0]}


# 前端构建产物存在时，直接由后端托管，单端口就能跑。
DIST_DIR = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"

if (DIST_DIR / "index.html").exists():
    assets_dir = DIST_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str) -> FileResponse:
        if full_path.startswith("api"):
            raise HTTPException(404, "Not Found")
        candidate = DIST_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(DIST_DIR / "index.html")
