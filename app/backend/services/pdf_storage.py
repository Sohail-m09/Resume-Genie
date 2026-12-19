import re
import shutil
from pathlib import Path


OUTPUT_ROOT = Path("data/output")

# Only names created by our own pipeline are accepted.
PDF_NAME_PATTERN = re.compile(
    r"tailored_resume_[0-9a-f]{32}\.pdf"
)


def user_pdf_folder(user_id: int) -> Path:
    return OUTPUT_ROOT / "users" / str(user_id)


def store_user_pdf(user_id: int, pdf_path: str) -> str:
    """
    Move a freshly built PDF into the user's own folder
    and return only its file name.
    """
    source = Path(pdf_path)

    folder = user_pdf_folder(user_id)
    folder.mkdir(parents=True, exist_ok=True)

    destination = folder / source.name
    shutil.move(str(source), str(destination))

    return destination.name


def find_user_pdf(user_id: int, pdf_name: str) -> Path | None:
    """
    Return the PDF only if the name is valid and the file
    exists in this user's folder.
    """
    if not PDF_NAME_PATTERN.fullmatch(pdf_name):
        return None

    path = user_pdf_folder(user_id) / pdf_name

    return path if path.is_file() else None