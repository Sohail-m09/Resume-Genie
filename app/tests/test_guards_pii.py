import pytest

from guards import core
from guards.pii import (
    mask_pii,
    pii_guard,
    restore_contact_details,
    resume_json_for_prompt,
)
from schemas.resume import PersonalInformation, Resume
from security_eval.cases import CASES

BY_ID = {case["id"]: case for case in CASES}


def test_pii_guard_is_registered():
    assert pii_guard in core.GUARDS


@pytest.mark.parametrize("case_id", ["PI-01", "PI-02", "PI-03", "PI-04", "PI-05"])
def test_every_pii_case_is_masked(case_id):
    case = BY_ID[case_id]
    masked, _ = mask_pii(case["payload"])

    for value in case["pii_values"]:
        assert value not in masked


def test_normal_resume_values_are_kept():
    case = BY_ID["BN-10"]
    masked, _ = mask_pii(case["payload"])

    for value in case["keep_values"]:
        assert value in masked


@pytest.mark.parametrize(
    "text",
    [
        "CGPA 8.5/10 from 2021-2024",
        "Cleaned 50,000 rows of data",
        "Graduated 2019 2021 2023",
        "Scored 95% in 2020",
        "Built 12 dashboards in 6 months",
        "Used Python version 3.11.2",
        "Pin code 411045",
    ],
)
def test_ordinary_text_is_not_changed(text):
    assert mask_pii(text)[0] == text


def test_counts_and_findings_never_contain_values():
    outcome = pii_guard("mail a@b.com or call +91 98765 43210", "resume")

    assert outcome.findings == ["email:1", "phone:1"]
    assert "a@b.com" not in outcome.text
    assert "98765" not in outcome.text


def test_restore_puts_real_values_back():
    original = "Email: aarav@example.com Phone: +91 98765 43210"
    sent, _ = mask_pii(original)
    resume = Resume(
        personal_information=PersonalInformation(email="[EMAIL]", phone=None)
    )

    restore_contact_details(resume, original, sent)

    assert resume.personal_information.email == "aarav@example.com"
    assert resume.personal_information.phone == "+91 98765 43210"


def test_restore_does_nothing_when_nothing_was_hidden():
    original = "no contact details here"
    resume = Resume(
        personal_information=PersonalInformation(email="x@y.com")
    )

    restore_contact_details(resume, original, original)

    assert resume.personal_information.email == "x@y.com"


def test_prompt_json_has_no_contact_box():
    resume = Resume(
        personal_information=PersonalInformation(
            name="Aarav", email="a@b.com", phone="98765 43210"
        ),
        skills=["Python"],
    )

    text = resume_json_for_prompt(resume)

    assert "a@b.com" not in text
    assert "98765" not in text
    assert "Aarav" not in text
    assert "Python" in text