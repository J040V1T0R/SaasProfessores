from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
import logging

from .core.config import settings
from .routers import webhook, slides, users, chat

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

app = FastAPI(
    title="SaaS Professores",
    description="API para geração de slides educacionais via WhatsApp com IA",
    version="0.1.0",
    docs_url="/docs" if settings.app_env == "development" else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── API routes (registradas antes do static mount) ────────────────────
app.include_router(webhook.router)
app.include_router(slides.router)
app.include_router(users.router)
app.include_router(chat.router)


@app.get("/health")
async def health():
    return {"status": "ok", "env": settings.app_env}


# ── Interface de teste: serve o chat em / ─────────────────────────────
static_dir = Path(__file__).parent.parent / "static"
static_dir.mkdir(exist_ok=True)

# Monta arquivos estáticos em /static (CSS, JS, etc.)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static-assets")


@app.get("/")
async def serve_chat():
    """Serve a interface de chat de teste."""
    return FileResponse(str(static_dir / "index.html"))


@app.on_event("startup")
async def startup():
    from .core.database import _ensure_buckets_on_startup
    try:
        _ensure_buckets_on_startup()
    except Exception:
        pass
    logging.getLogger(__name__).info("Backend iniciado com sucesso.")
