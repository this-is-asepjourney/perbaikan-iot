import json
import logging
from typing import Any

import httpx

from perbaikan_iot.core.config import settings

logger = logging.getLogger(__name__)


class AaronCoreError(Exception):
    """Raised when a required Aaron Core API request fails."""

    def __init__(self, detail: str, status_code: int = 502) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


class AaronCoreClient:
    """HTTP client for Aaron Core v3.5 authenticated via X-Aaron-Key."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float | None = None,
    ) -> None:
        self.base_url = (base_url if base_url is not None else settings.AARON_CORE_URL).rstrip("/")
        self.api_key = api_key if api_key is not None else settings.AARON_API_KEY
        self.timeout = timeout if timeout is not None else settings.AARON_HTTP_TIMEOUT

    def is_configured(self) -> bool:
        return bool(self.base_url and self.api_key)

    def _headers(self) -> dict[str, str]:
        if not self.api_key:
            raise AaronCoreError("AARON_API_KEY is not configured.", status_code=503)
        return {"X-Aaron-Key": self.api_key}

    def build_event_topic(self, device_serial: str, event: str) -> str:
        safe_serial = (device_serial or "UNKNOWN").strip().replace("/", "_").replace(" ", "_")
        safe_event = event.strip().replace("/", "_").replace(" ", "_")
        prefix = settings.AARON_MQTT_PREFIX.strip("/")
        return f"{prefix}/{safe_serial}/{safe_event}"

    def _request_json(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.request(
                    method,
                    url,
                    headers=self._headers(),
                    params=params,
                    json=json_body,
                )
        except httpx.RequestError as exc:
            raise AaronCoreError(
                f"Cannot reach Aaron Core at {self.base_url}: {exc}",
                status_code=502,
            ) from exc

        if resp.status_code >= 400:
            if resp.status_code in {401, 403}:
                # Never propagate upstream Aaron Core 401/403 as client 401/403,
                # otherwise the browser treats it as an expired app JWT and logs the user out.
                raise AaronCoreError(
                    f"Aaron Core rejected X-Aaron-Key (HTTP {resp.status_code}). "
                    "Check AARON_API_KEY in .env.",
                    status_code=502,
                )
            raise AaronCoreError(
                f"Aaron Core returned HTTP {resp.status_code} for {path}: {resp.text[:300]}",
                status_code=404 if resp.status_code == 404 else 502,
            )
        try:
            return resp.json()
        except ValueError:
            return {"raw": resp.text}

    def get_eternal_summary(self) -> Any:
        return self._request_json("GET", "/api/eternal/summary")

    def get_pt_summary(self) -> Any:
        return self._request_json("GET", "/api/iot/pt/summary")

    def get_mqtt_logs(
        self,
        *,
        group: str | None = None,
        device: str | None = None,
        limit: int = 50,
    ) -> Any:
        params: dict[str, Any] = {"limit": limit}
        if group:
            params["group"] = group
        if device:
            params["device"] = device
        return self._request_json("GET", "/api/mqtt/logs", params=params)

    def get_mqtt_live(self, *, group: str = "aaron", limit: int = 30) -> Any:
        return self._request_json(
            "GET",
            "/api/mqtt/live",
            params={"group": group, "limit": limit},
        )

    def get_server_pulse(self) -> Any:
        return self._request_json("GET", "/api/relay/server-pulse")

    def publish_mqtt(
        self,
        topic: str,
        payload: dict[str, Any],
        *,
        qos: int = 0,
        retain: bool = False,
    ) -> dict[str, Any] | None:
        if not self.is_configured():
            return None
        try:
            result = self._request_json(
                "POST",
                "/api/mqtt/publish",
                json_body={
                    "topic": topic,
                    "payload": json.dumps(payload, default=str),
                    "qos": qos,
                    "retain": retain,
                },
            )
            return result if isinstance(result, dict) else {"result": result}
        except AaronCoreError as exc:
            logger.warning("Failed to publish MQTT event to Aaron Core (%s): %s", topic, exc.detail)
            return None

    def ingest_mqtt(
        self,
        topic: str,
        payload: dict[str, Any],
        *,
        qos: int = 0,
        retained: bool = False,
    ) -> dict[str, Any] | None:
        if not self.is_configured():
            return None
        try:
            result = self._request_json(
                "POST",
                "/api/mqtt/ingest",
                json_body={
                    "topic": topic,
                    "payload": payload,
                    "qos": qos,
                    "retained": retained,
                },
            )
            return result if isinstance(result, dict) else {"result": result}
        except AaronCoreError as exc:
            logger.warning("Failed to ingest MQTT event to Aaron Core (%s): %s", topic, exc.detail)
            return None

    def upload_storage(
        self,
        *,
        bucket: str,
        filename: str,
        content: bytes,
        content_type: str,
    ) -> dict[str, Any]:
        url = f"{self.base_url}/api/storage/upload"
        try:
            with httpx.Client(timeout=max(self.timeout, 15.0)) as client:
                resp = client.post(
                    url,
                    headers=self._headers(),
                    data={"bucket": bucket},
                    files={"file": (filename, content, content_type)},
                )
        except httpx.RequestError as exc:
            raise AaronCoreError(
                f"Cannot upload to Aaron Core storage at {self.base_url}: {exc}",
                status_code=502,
            ) from exc

        if resp.status_code >= 400:
            raise AaronCoreError(
                f"Aaron storage upload failed (HTTP {resp.status_code}): {resp.text[:300]}",
                status_code=502,
            )
        data = resp.json()
        return data if isinstance(data, dict) else {"data": data}

    def trigger_database_backup(
        self,
        *,
        database_name: str = "perbaikan_iot",
        engine: str = "postgresql",
    ) -> dict[str, Any]:
        result = self._request_json(
            "POST",
            "/api/databases/backup",
            json_body={"engine": engine, "database_name": database_name},
        )
        return result if isinstance(result, dict) else {"result": result}


def get_aaron_client() -> AaronCoreClient:
    return AaronCoreClient()
