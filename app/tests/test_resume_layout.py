from resume_generator.latex_generator import format_education, format_projects
from resume_generator.tailoring import TailoredEducation, TailoredProject


def make_project(name="Demo", technologies=("Python", "FastAPI"), bullets=("Built it.",)):
    return TailoredProject(
        name=name,
        technologies=list(technologies),
        bullets=list(bullets),
    )


def test_tech_stack_is_on_its_own_line_below_the_project_name():
    text = format_projects([make_project()])
    lines = text.split("\n")

    assert lines[0] == r"\noindent\textbf{Demo}\par"
    assert "Python, FastAPI" in lines[1]
    assert "\\hfill" not in text


def test_bullets_follow_the_tech_stack_without_an_empty_line():
    text = format_projects([make_project()])
    assert r"\par" + "\n" + r"\begin{itemize}" in text
    assert r"\\" not in text


def test_project_without_bullets_has_no_empty_list():
    text = format_projects([make_project(bullets=())])
    assert "itemize" not in text


def test_project_without_technologies_has_no_empty_line():
    text = format_projects([make_project(technologies=())])
    assert "textit" not in text


def test_each_education_entry_is_its_own_paragraph():
    text = format_education(
        [
            TailoredEducation(
                degree="B.E.", institution="Univ", year="2025", details="CGPA 7"
            ),
            TailoredEducation(degree="HSC", institution="Board", year="2021"),
        ]
    )

    assert text.count(r"\noindent") == 2
    assert text.count(r"\par") == 3
    assert "CGPA 7" in text


def test_special_characters_are_still_escaped():
    text = format_projects(
        [make_project(name="R&D tool", bullets=("Cut cost by 50%",))]
    )

    assert r"R\&D" in text
    assert r"50\%" in text