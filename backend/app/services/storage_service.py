import hashlib
import os
import re
import uuid
from pathlib import Path
from typing import Tuple, Optional
from fastapi import HTTPException, status
from fastapi.responses import FileResponse, Response
from app.config import settings

ALLOWED_EXTENSIONS = {
    "FIR_PDF": ".pdf",
    "SCAN_OCR": ".pdf",
    "CDR_CSV": ".csv",
    "BANK_CSV": ".csv",
    "SURVEILLANCE_CSV": ".csv",
}

BLOCKED_EXTENSIONS = {
    ".exe", ".bat", ".cmd", ".sh", ".py", ".pl", ".php",
    ".js", ".html", ".htm", ".svg", ".vbs", ".ps1", ".jar"
}


class StorageService:
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Sanitizes file name to prevent path traversal and injection."""
        raw = Path(filename or "evidence").name
        # Remove null bytes and ASCII control characters
        cleaned = re.sub(r"[\x00-\x1f\x7f]", "", raw)
        # Remove directory separators and illegal symbols
        cleaned = re.sub(r'[\\/:*?"<>|]', "_", cleaned)
        cleaned = cleaned.lstrip(".")
        return cleaned or "evidence"

    @classmethod
    def validate_file_content(cls, content: bytes, file_type: str, filename: str) -> str:
        """Validates file magic bytes and extensions against malicious uploads."""
        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The uploaded evidence file is empty.",
            )
        if len(content) > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Evidence file exceeds the {settings.MAX_UPLOAD_SIZE // (1024 * 1024)} MB limit.",
            )

        sanitized_name = cls.sanitize_filename(filename)
        extension = Path(sanitized_name).suffix.lower()

        if extension in BLOCKED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Executable and script file extensions ({extension}) are strictly prohibited.",
            )

        expected_ext = ALLOWED_EXTENSIONS.get(file_type)
        if expected_ext and extension != expected_ext:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Mismatched extension: {file_type} requires {expected_ext} file (got {extension}).",
            )

        # PDF Magic Byte check
        if file_type in {"FIR_PDF", "SCAN_OCR"}:
            if not content.startswith(b"%PDF-"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="The uploaded file is not a valid PDF (missing %PDF- magic header).",
                )

        return sanitized_name

    @classmethod
    def save_evidence(cls, content: bytes, file_type: str, filename: str, case_id: int) -> Tuple[str, str, int, str]:
        """
        Stores evidence in private storage using randomized UUID identifier.
        Returns: (relative_storage_path, sha256_checksum, file_size, sanitized_name)
        """
        sanitized_name = cls.validate_file_content(content, file_type, filename)
        extension = Path(sanitized_name).suffix.lower()
        sha256_hash = hashlib.sha256(content).hexdigest()
        file_size = len(content)

        # Randomized storage identifier to eliminate predictable file URL enumeration
        random_id = uuid.uuid4().hex
        stored_filename = f"{random_id}{extension}"

        # Private Local Storage Backend
        case_dir = Path(settings.UPLOAD_DIR) / f"case_{case_id}"
        case_dir.mkdir(parents=True, exist_ok=True)
        absolute_path = case_dir / stored_filename
        absolute_path.write_bytes(content)

        # Restrict permissions on POSIX systems (chmod 600)
        try:
            os.chmod(absolute_path, 0o600)
        except Exception:
            pass

        return str(absolute_path), sha256_hash, file_size, sanitized_name

    @classmethod
    def get_secure_download_response(cls, file_path_str: str, original_filename: str, file_type: str) -> Response:
        """Returns secure FileResponse with anti-sniffing and attachment disposition."""
        path = Path(file_path_str)
        if not path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Physical evidence file not found in secure storage vault.",
            )

        media_type = "application/pdf" if file_type in {"FIR_PDF", "SCAN_OCR"} else "text/csv"
        safe_name = cls.sanitize_filename(original_filename)

        headers = {
            "Content-Disposition": f'attachment; filename="{safe_name}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-cache, no-store, must-revalidate",
        }

        return FileResponse(
            path=str(path),
            media_type=media_type,
            filename=safe_name,
            headers=headers,
        )
