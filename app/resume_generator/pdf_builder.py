import logging
import shutil
import subprocess
from pathlib import Path


logger = logging.getLogger(__name__)

LATEX_TIMEOUT_SECONDS = 90


def build_pdf(
    latex_source: str,
    output_directory: str = "data/output",
    filename: str = "tailored_resume",
) -> Path:
    """
    Write LaTeX source to disk and compile it into a PDF.

    Detailed LaTeX errors are logged on the server only.
    """

    output_path = Path(output_directory)
    output_path.mkdir(
        parents=True,
        exist_ok=True,
    )

    tex_path = output_path / f"{filename}.tex"

    tex_path.write_text(
        latex_source,
        encoding="utf-8",
    )

    pdflatex = shutil.which("pdflatex")

    if pdflatex is None:
        raise RuntimeError(
            "pdflatex was not found. "
            "Install MiKTeX or TeX Live and make sure "
            "pdflatex is available on PATH."
        )

    try:
        result = subprocess.run(
            [
                pdflatex,
                "-interaction=nonstopmode",
                "-halt-on-error",
                "-no-shell-escape",
                f"-output-directory={output_path}",
                str(tex_path),
            ],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=LATEX_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        logger.error(
            "LaTeX compilation timed out after %s seconds.",
            LATEX_TIMEOUT_SECONDS,
        )
        raise RuntimeError("LaTeX compilation timed out.")

    if result.returncode != 0:
        logger.error(
            "LaTeX compilation failed:\n%s",
            result.stdout[-3000:],
        )
        raise RuntimeError("LaTeX compilation failed.")

    pdf_path = output_path / f"{filename}.pdf"

    if not pdf_path.exists():
        raise RuntimeError(
            "LaTeX compilation completed, "
            "but the expected PDF was not created."
        )

    return pdf_path