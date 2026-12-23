import pytest

from resume_generator.latex_safety import (
    EMAIL_PATTERN,
    build_link,
    escape_latex,
    normalize_url,
)


def test_escapes_special_characters():
    assert escape_latex("50% & {x}") == r"50\% \& \{x\}"


def test_backslash_is_escaped_once():
    assert escape_latex("a\\b") == r"a\textbackslash{}b"


def test_none_becomes_empty_string():
    assert escape_latex(None) == ""


def test_normalize_url_adds_https():
    assert (
        normalize_url("github.com/user-name")
        == "https://github.com/user-name"
    )


@pytest.mark.parametrize(
    "bad",
    [
        "evil.com}\\input{x}",
        "https://a.com/$x",
        "https://a.com/%41",
        "https://a.com/a b",
    ],
)
def test_unsafe_urls_are_rejected(bad):
    assert normalize_url(bad) is None


def test_build_link():
    assert build_link(None, "my_site") == r"my\_site"
    assert (
        build_link("https://a.com", "a.com")
        == r"\href{https://a.com}{a.com}"
    )


def test_email_pattern():
    assert EMAIL_PATTERN.match("john.doe+1@mail.example.com")
    assert not EMAIL_PATTERN.match("a@b.com}")
    assert not EMAIL_PATTERN.match("a@b.com\\input")