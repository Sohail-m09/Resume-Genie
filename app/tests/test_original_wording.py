import types

from guards.grounding import keep_original_wording
from resume_generator.latex_safety import normalize_url
from schemas.resume import PersonalInformation, Project, Resume

LINKEDIN = "https://www.linkedin.com/in/"


def make_pair():
    original = Resume(
        personal_information=PersonalInformation(),
        summary="Hands-on experience.",
        skills=["Python", "MCP"],
        projects=[
            Project(
                name="VoiceOps",
                technologies=["Python", "FastAPI"],
                description="Built a voice assistant. Tested retrieval.",
            )
        ],
    )
    tailored = types.SimpleNamespace(
        summary="Production-ready expert.",
        skills=["Python"],
        projects=[
            types.SimpleNamespace(
                name="VoiceOps",
                technologies=["Python", "Docker"],
                bullets=["Containerized with Docker."],
            )
        ],
    )
    return original, tailored


def test_invented_claims_are_replaced_by_original_words(monkeypatch):
    monkeypatch.delenv("GUARD_MODE", raising=False)
    original, tailored = make_pair()

    keep_original_wording(original, tailored)

    project = tailored.projects[0]
    assert project.technologies == ["Python", "FastAPI"]
    assert project.bullets == ["Built a voice assistant.", "Tested retrieval."]
    assert tailored.summary == "Hands-on experience."


def test_dropped_skills_come_back(monkeypatch):
    monkeypatch.delenv("GUARD_MODE", raising=False)
    original, tailored = make_pair()

    keep_original_wording(original, tailored)

    assert tailored.skills == ["Python", "MCP"]


def test_log_mode_changes_nothing(monkeypatch):
    monkeypatch.setenv("GUARD_MODE", "log")
    original, tailored = make_pair()

    keep_original_wording(original, tailored)

    assert tailored.summary == "Production-ready expert."


def test_username_becomes_a_real_profile_link():
    assert normalize_url("mominsohail", LINKEDIN) == LINKEDIN + "mominsohail"


def test_address_without_a_domain_is_not_linked():
    assert normalize_url("mominsohail") is None
    assert normalize_url("github.com/user") == "https://github.com/user"