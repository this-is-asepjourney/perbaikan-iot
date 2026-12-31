import logging

from fastapi import Depends, FastAPI, Header, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from perbaikan_iot.api.v1.router import api_router
from perbaikan_iot.core.config import settings
from perbaikan_iot.core.database import get_db
from perbaikan_iot.schemas.homelab import AaronWebhookPayload, AaronWebhookResponse
from perbaikan_iot.services.ticket_service import TicketService

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.1.0",
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
        docs_url=f"{settings.API_V1_PREFIX}/docs",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(_request: Request, exc: IntegrityError) -> JSONResponse:
        logger.warning("Database integrity error: %s", exc.orig)
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": "A database constraint was violated (duplicate or invalid reference)."},
        )

    @app.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/health", tags=["Health"])
    def api_health_check(db: Session = Depends(get_db)) -> dict[str, object]:
        db_ok = True
        try:
            db.execute(text("SELECT 1"))
        except Exception:
            db_ok = False
        return {
            "ok": db_ok,
            "service": "perbaikan-iot",
            "database": "ok" if db_ok else "error",
            "aaron_core_configured": settings.aaron_configured,
        }

    @app.post(
        "/api/webhooks/aaron",
        response_model=AaronWebhookResponse,
        tags=["Aaron Core v3.5 Integration"],
    )
    def receive_aaron_webhook(
        payload: AaronWebhookPayload,
        x_webhook_secret: str | None = Header(default=None, alias="X-Webhook-Secret"),
        db: Session = Depends(get_db),
    ) -> AaronWebhookResponse:
        return TicketService(db).handle_aaron_webhook(payload, x_webhook_secret)

    app.include_router(api_router, prefix=settings.API_V1_PREFIX)
    return app


app = create_app()
