import logging
from pathlib import Path
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from perbaikan_iot.core.config import settings
from perbaikan_iot.core.storage import PhotoValidationError, resolve_photo_path, validate_and_save_photo
from perbaikan_iot.models.repair import RepairPhoto
from perbaikan_iot.models.user import User
from perbaikan_iot.repositories.repair_repo import RepairRepository
from perbaikan_iot.schemas.repair import RepairPhotoResponse
from perbaikan_iot.services.aaron_client import AaronCoreError, get_aaron_client
from perbaikan_iot.services.activity_log_service import record_activity
from perbaikan_iot.services.repair_service import serialize_photo

logger = logging.getLogger(__name__)


class PhotoService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repairs = RepairRepository(db)

    async def upload_photo(
        self,
        *,
        repair_id: UUID,
        photo_type: str,
        file: UploadFile,
        actor: User,
    ) -> RepairPhotoResponse:
        if photo_type not in {"before", "after"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="photo_type must be 'before' or 'after'.",
            )
        repair = self.repairs.get_by_id(repair_id)
        if not repair:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repair record not found.")

        content = await file.read(settings.max_photo_bytes + 1)
        try:
            rel_path, content_type, file_size = validate_and_save_photo(
                repair_id=repair_id,
                photo_type=photo_type,
                content=content,
                storage_root=settings.photo_storage_path,
                max_bytes=settings.max_photo_bytes,
            )
        except PhotoValidationError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

        safe_original_name = Path(file.filename or "upload").name[:255]
        storage_backend = "local"
        minio_bucket: str | None = None
        object_key: str | None = None
        external_url: str | None = None

        aaron = get_aaron_client()
        mode = settings.PHOTO_STORAGE_MODE.lower()
        if mode == "aaron" or (mode == "auto" and aaron.is_configured()):
            try:
                uploaded = aaron.upload_storage(
                    bucket=settings.AARON_MINIO_BUCKET,
                    filename=f"{repair.repair_code}_{photo_type}_{safe_original_name}",
                    content=content,
                    content_type=content_type,
                )
                storage_backend = "aaron_minio"
                minio_bucket = str(uploaded.get("bucket") or settings.AARON_MINIO_BUCKET)
                object_key = str(
                    uploaded.get("object_key") or uploaded.get("key") or uploaded.get("filename") or ""
                ) or None
                external_url = str(uploaded.get("url") or uploaded.get("public_url") or "") or None
            except AaronCoreError as exc:
                if mode == "aaron":
                    raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
                logger.warning("Aaron MinIO upload failed; keeping local copy: %s", exc.detail)

        photo = self.repairs.add_photo(
            repair_id=repair_id,
            photo_type=photo_type,
            file_path=rel_path,
            original_filename=safe_original_name,
            content_type=content_type,
            file_size=file_size,
            storage_backend=storage_backend,
            minio_bucket=minio_bucket,
            object_key=object_key,
            external_url=external_url,
        )
        record_activity(
            self.db,
            user_id=actor.id,
            action="repair_photo_uploaded",
            entity_type="repair_photo",
            entity_id=str(photo.id),
            description=(
                f"Uploaded '{photo_type}' photo for repair {repair.repair_code} "
                f"({safe_original_name}, {file_size} bytes, backend={storage_backend})."
            ),
        )
        self.db.commit()
        self.db.refresh(photo)
        return serialize_photo(photo)

    def get_photo_file(self, *, repair_id: UUID, photo_id: UUID) -> tuple[RepairPhoto, Path]:
        photo = self.repairs.get_photo(repair_id, photo_id)
        if not photo:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Photo not found.")
        try:
            path = resolve_photo_path(photo.file_path, settings.photo_storage_path)
        except PhotoValidationError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
        if not path.is_file():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Photo file missing from storage.",
            )
        return photo, path
