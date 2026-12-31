from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from perbaikan_iot.api.deps import get_current_user, require_admin
from perbaikan_iot.core.config import settings
from perbaikan_iot.core.database import get_db
from perbaikan_iot.models.user import User
from perbaikan_iot.schemas.homelab import (
    AaronBackupResponse,
    AaronLiveDevicesResponse,
    AaronMqttTestRequest,
    AaronStatusResponse,
)
from perbaikan_iot.services.aaron_client import AaronCoreError, get_aaron_client
from perbaikan_iot.services.activity_log_service import record_activity

router = APIRouter(prefix="/aaron", tags=["Aaron Core v3.5 Integration"])


@router.get("/status", response_model=AaronStatusResponse)
def get_aaron_status(
    _current_user: User = Depends(get_current_user),
) -> AaronStatusResponse:
    aaron = get_aaron_client()
    configured = aaron.is_configured()
    pulse: dict[str, Any] | None = None
    reachable = False
    error: str | None = None

    if configured:
        try:
            raw = aaron.get_server_pulse()
            pulse = raw if isinstance(raw, dict) else {"data": raw}
            reachable = True
        except AaronCoreError as exc:
            error = exc.detail
    else:
        error = "AARON_API_KEY is not configured."

    return AaronStatusResponse(
        configured=configured,
        reachable=reachable,
        base_url=aaron.base_url,
        mqtt_prefix=settings.AARON_MQTT_PREFIX,
        minio_bucket=settings.AARON_MINIO_BUCKET,
        photo_storage_mode=settings.PHOTO_STORAGE_MODE,
        webhook_secret_enabled=bool(settings.WEBHOOK_SECRET),
        server_pulse=pulse,
        error=error,
    )


@router.get("/devices/live", response_model=AaronLiveDevicesResponse)
def get_live_devices(
    _current_user: User = Depends(get_current_user),
) -> AaronLiveDevicesResponse:
    aaron = get_aaron_client()
    if not aaron.is_configured():
        return AaronLiveDevicesResponse(
            errors=["Aaron Core is not configured (missing AARON_API_KEY)."]
        )

    eternal: Any = None
    pt: Any = None
    errors: list[str] = []

    try:
        eternal = aaron.get_eternal_summary()
    except AaronCoreError as exc:
        errors.append(f"Eternal summary: {exc.detail}")

    try:
        pt = aaron.get_pt_summary()
    except AaronCoreError as exc:
        errors.append(f"PT Industrial summary: {exc.detail}")

    return AaronLiveDevicesResponse(eternal=eternal, pt_industrial=pt, errors=errors)


@router.get("/mqtt/logs")
def get_mqtt_logs(
    group: str | None = Query(default=None),
    device: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    _current_user: User = Depends(get_current_user),
) -> Any:
    aaron = get_aaron_client()
    if not aaron.is_configured():
        raise HTTPException(
            status_code=503,
            detail="Aaron Core API key is not configured.",
        )
    try:
        return aaron.get_mqtt_logs(group=group, device=device, limit=limit)
    except AaronCoreError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.get("/mqtt/live")
def get_mqtt_live(
    group: str = Query(default="aaron"),
    limit: int = Query(default=30, ge=1, le=100),
    _current_user: User = Depends(get_current_user),
) -> Any:
    aaron = get_aaron_client()
    if not aaron.is_configured():
        raise HTTPException(
            status_code=503,
            detail="Aaron Core API key is not configured.",
        )
    try:
        return aaron.get_mqtt_live(group=group, limit=limit)
    except AaronCoreError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@router.post("/mqtt/test")
def test_mqtt_ingest(
    payload: AaronMqttTestRequest,
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    aaron = get_aaron_client()
    if not aaron.is_configured():
        raise HTTPException(
            status_code=503,
            detail="Aaron Core API key is not configured.",
        )
    topic = aaron.build_event_topic(payload.device_serial, payload.event)
    event_body = {
        "MCID": payload.device_serial.upper(),
        "device_serial": payload.device_serial.upper(),
        "event": payload.event,
        "status": "ok",
        "actor": current_user.username,
        "message": payload.message,
        "time": datetime.now(timezone.utc).isoformat(),
    }
    res = aaron.ingest_mqtt(topic, event_body)
    if res is None:
        raise HTTPException(
            status_code=502,
            detail="Failed to ingest test event to Aaron Core MQTT Hub.",
        )
    return {"ok": True, "topic": topic, "payload": event_body, "aaron_response": res}


@router.post("/backup", response_model=AaronBackupResponse)
def trigger_database_backup(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AaronBackupResponse:
    aaron = get_aaron_client()
    if not aaron.is_configured():
        raise HTTPException(
            status_code=503,
            detail="Aaron Core API key is not configured.",
        )
    try:
        result = aaron.trigger_database_backup(
            database_name="perbaikan_iot",
            engine="postgresql",
        )
    except AaronCoreError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    record_activity(
        db,
        user_id=admin.id,
        action="database_backup_triggered",
        entity_type="database",
        entity_id="perbaikan_iot",
        description="Triggered streaming PostgreSQL backup via Aaron Core v3.5.",
    )
    db.commit()
    return AaronBackupResponse(
        ok=True,
        database_name="perbaikan_iot",
        engine="postgresql",
        result=result,
    )
