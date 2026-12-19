import pytest

from backend.services import pdf_storage

VALID = "tailored_resume_" + "a" * 32 + ".pdf"


@pytest.fixture(autouse=True)
def temp_root(tmp_path, monkeypatch):
    monkeypatch.setattr(pdf_storage, "OUTPUT_ROOT", tmp_path)


def make_pdf(tmp_path):
    path = tmp_path / VALID
    path.write_bytes(b"%PDF-1.4 test")
    return path


def test_store_moves_pdf_and_returns_name(tmp_path):
    source = make_pdf(tmp_path)

    name = pdf_storage.store_user_pdf(1, str(source))

    assert name == VALID
    assert not source.exists()
    assert pdf_storage.find_user_pdf(1, VALID) is not None


def test_other_user_cannot_find_pdf(tmp_path):
    source = make_pdf(tmp_path)
    pdf_storage.store_user_pdf(1, str(source))

    assert pdf_storage.find_user_pdf(2, VALID) is None


@pytest.mark.parametrize(
    "bad",
    ["../secret.pdf", "..\\secret.pdf", "tailored_resume_x.pdf", "resume.pdf", ""],
)
def test_bad_names_are_rejected(bad):
    assert pdf_storage.find_user_pdf(1, bad) is None