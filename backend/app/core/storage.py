import io
from pathlib import Path
from uuid import UUID, uuid4

from PIL import Image, UnidentifiedImageError

ALLOWED_FORMATS: dict[str, tuple[str, str]] = {
    "JPEG": (".jpg", "image/jpeg"),
    "PNG": (".png", "image/png"),
    "WEBP": (".webp", "image/webp"),
}


class PhotoValidationError(ValueError):
    """Raised when an uploaded photo fails validation."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def validate_and_save_photo(
    repair_id: UUID,
    photo_type: str,
    content: bytes,
    storage_root: Path,
    max_bytes: int,
) -> tuple[str, str, int]:
    if not content:
        raise PhotoValidationError("Uploaded image file is empty.", status_code=400)
    if len(content) > max_bytes:
        max_mb = max_bytes / (1024 * 1024)
        raise PhotoValidationError(
            f"Image exceeds maximum allowed size of {max_mb:.0f} MB.",
            status_code=413,
        )

    try:
        with Image.open(io.BytesIO(content)) as img:
            image_format = (img.format or "").upper()
            if image_format not in ALLOWED_FORMATS:
                raise PhotoValidationError(
                    "Unsupported image format. Allowed formats: JPEG, PNG, WEBP.",
                    status_code=400,
                )
            img.verify()
    except PhotoValidationError:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise PhotoValidationError(
            "Invalid or corrupted image file.",
            status_code=400,
        ) from exc

    safe_ext, canonical_mime = ALLOWED_FORMATS[image_format]
    safe_type = "before" if photo_type == "before" else "after"
    relative_path = Path(str(repair_id)) / f"{safe_type}_{uuid4().hex}{safe_ext}"

    resolved_root = storage_root.resolve()
    resolved_root.mkdir(parents=True, exist_ok=True)
    target_path = (resolved_root / relative_path).resolve()

    if not target_path.is_relative_to(resolved_root):
        raise PhotoValidationError("Invalid storage path.", status_code=400)

    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_bytes(content)

    return relative_path.as_posix(), canonical_mime, len(content)


def resolve_photo_path(relative_path: str, storage_root: Path) -> Path:
    resolved_root = storage_root.resolve()
    target_path = (resolved_root / relative_path).resolve()
    if not target_path.is_relative_to(resolved_root):
        raise PhotoValidationError("Invalid photo path.", status_code=400)
    return target_path
