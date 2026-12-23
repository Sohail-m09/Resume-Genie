import re


_LATEX_ESCAPES = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}

_ESCAPE_PATTERN = re.compile(
    "|".join(re.escape(char) for char in _LATEX_ESCAPES)
)

# Conservative patterns: anything outside them is not made a link.
EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9._+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$"
)
URL_PATTERN = re.compile(
    r"^https?://[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)+([/:?][A-Za-z0-9\-._~/:?=+]*)?$"
)
HANDLE_PATTERN = re.compile(r"^[A-Za-z0-9\-_]+$")


def escape_latex(text) -> str:
    """
    Escape characters that have special meaning in LaTeX.
    Single pass, so escaped output is never escaped again.
    """
    if text is None:
        return ""

    return _ESCAPE_PATTERN.sub(
        lambda match: _LATEX_ESCAPES[match.group()],
        str(text),
    )


def normalize_url(value: str, profile_base: str | None = None):
    """Return a safe https URL, or None if it looks unsafe."""
    url = value.strip()

    if profile_base and HANDLE_PATTERN.match(url):
        url = profile_base + url  # a bare username
    elif not url.startswith(("http://", "https://")):
        url = "https://" + url

    return url if URL_PATTERN.match(url) else None


def build_link(url: str | None, label: str) -> str:
    """Clickable link if the URL is safe, otherwise plain text."""
    if url:
        return rf"\href{{{url}}}{{{escape_latex(label)}}}"

    return escape_latex(label)