from pathlib import Path
import re
import shutil
import uuid
from fastapi import HTTPException


MAX_FILE_SIZE = 5 * 1024 * 1024
UPLOAD_ROOT = Path("data/uploads")

def validate_pdf_file(
    filename: str | None,
    content_type: str | None,
    content: bytes,
) -> None:
    """
    Validate an uploaded PDF file.
    """

    if not filename:
        raise HTTPException(
            status_code=400,
            detail="A filename is required.",
        )

    if content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported.",
        )

    if not content.startswith(b"%PDF"):
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is not a valid PDF.",
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 5 MB limit.",
        )


def sanitize_filename(filename: str) -> str:
    """Remove unsafe characters from uploaded filenames."""
    safe_name = Path(filename).name
    safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", safe_name)
    if safe_name in ("", ".", ".."):
        safe_name = "upload.pdf"
    return safe_name


def cleanup_file(
    file_path: str,
) -> None:
    """
    Remove a temporary uploaded file if it exists.
    """

    path = Path(file_path)

    if path.exists():
        path.unlink()

def save_upload(content: bytes, filename: str) -> Path:
    """
    Save an upload inside its own random folder, so two uploads
    with the same name can never overwrite each other.
    """
    unique_dir = UPLOAD_ROOT / uuid.uuid4().hex
    unique_dir.mkdir(parents=True, exist_ok=True)

    file_path = unique_dir / sanitize_filename(filename)
    file_path.write_bytes(content)

    return file_path


def cleanup_upload(file_path: str) -> None:
    """Remove an upload and its unique folder."""
    path = Path(file_path)

    # Only delete folders created by save_upload().
    if path.parent.parent == UPLOAD_ROOT:
        shutil.rmtree(path.parent, ignore_errors=True)