from sqlalchemy.orm import Session

from perbaikan_iot.models.setting import SystemSetting
from perbaikan_iot.models.user import User
from perbaikan_iot.schemas.dashboard import SystemSettingsResponse, SystemSettingsUpdate
from perbaikan_iot.services.activity_log_service import record_activity

DEFAULT_SETTINGS: dict[str, bool] = {
    "allow_technician_device_registration": True,
    "require_photo_before": False,
    "allow_technician_edit_any_repair": False,
}


def _to_bool(raw: str | None, fallback: bool) -> bool:
    if raw is None:
        return fallback
    return raw.strip().lower() in {"true", "1", "yes"}


class SettingsService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_settings(self) -> SystemSettingsResponse:
        rows = {row.key: row.value for row in self.db.query(SystemSetting).all()}
        return SystemSettingsResponse(
            allow_technician_device_registration=_to_bool(
                rows.get("allow_technician_device_registration"),
                DEFAULT_SETTINGS["allow_technician_device_registration"],
            ),
            require_photo_before=_to_bool(
                rows.get("require_photo_before"),
                DEFAULT_SETTINGS["require_photo_before"],
            ),
            allow_technician_edit_any_repair=_to_bool(
                rows.get("allow_technician_edit_any_repair"),
                DEFAULT_SETTINGS["allow_technician_edit_any_repair"],
            ),
        )

    def ensure_defaults(self) -> None:
        existing = {row.key for row in self.db.query(SystemSetting).all()}
        changed = False
        for key, default_val in DEFAULT_SETTINGS.items():
            if key not in existing:
                self.db.add(SystemSetting(key=key, value="true" if default_val else "false"))
                changed = True
        if changed:
            self.db.commit()

    def update_settings(
        self,
        payload: SystemSettingsUpdate,
        actor: User,
    ) -> SystemSettingsResponse:
        updates = payload.model_dump(exclude_none=True)
        changes: list[str] = []
        for key, value in updates.items():
            str_value = "true" if value else "false"
            row = self.db.get(SystemSetting, key)
            if row is None:
                self.db.add(SystemSetting(key=key, value=str_value))
                changes.append(f"{key}={str_value}")
            elif row.value != str_value:
                old = row.value
                row.value = str_value
                changes.append(f"{key}: {old} -> {str_value}")

        if changes:
            record_activity(
                self.db,
                user_id=actor.id,
                action="settings_updated",
                entity_type="system_setting",
                description="Updated system settings: " + ", ".join(changes),
            )
            self.db.commit()
        return self.get_settings()
