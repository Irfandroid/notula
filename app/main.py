from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .config import BASE_DIR, Settings
from .llm import LLMClient, LLMError, get_llm
from .models import OutputValidationError, TranscriptIn
from .service import generate_minutes

templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))


def create_app(settings: Settings | None = None, llm: LLMClient | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    app = FastAPI(title="Notula", docs_url=None, redoc_url=None)
    app.state.settings = settings
    app.state.llm = llm
    app.mount("/static", StaticFiles(directory=str(BASE_DIR / "app" / "static")), name="static")

    def require_llm(request: Request) -> LLMClient:
        if request.app.state.llm is not None:
            return request.app.state.llm
        try:
            request.app.state.llm = get_llm(settings)
        except LLMError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return request.app.state.llm

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request):
        return templates.TemplateResponse(
            request,
            "index.html",
            {
                "provider": settings.llm_provider,
                "model": settings.model_name,
                "provider_ready": settings.provider_ready,
            },
        )

    @app.get("/api/health")
    def health():
        return {
            "status": "ok",
            "provider": settings.llm_provider,
            "model": settings.model_name,
            "configured": settings.provider_ready,
        }

    @app.post("/api/minutes")
    def minutes(payload: TranscriptIn, request: Request):
        llm = require_llm(request)
        try:
            return generate_minutes(payload.transcript, llm, settings.llm_provider, settings.model_name)
        except LLMError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        except OutputValidationError as exc:
            raise HTTPException(status_code=502, detail=f"The model's minutes were rejected: {exc}") from exc

    return app


app = create_app()
