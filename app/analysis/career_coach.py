from llm.gemini import get_gemini_model
from retrieval.chroma_retriever import retrieve_resume_context
from rag.context_builder import build_resume_context
from analysis.career_coach_prompt import (
    build_career_coach_prompt,
)
from guards.output import check_answer


def _answer_text(content) -> str:
    """Turn the model's reply into plain text."""

    if isinstance(content, str):
        return content

    if isinstance(content, list):

        text_parts = []

        for block in content:

            if isinstance(block, dict):

                text = block.get("text")

                if isinstance(text, str):
                    text_parts.append(text)

        return "\n".join(text_parts)

    return str(content)


def _checked(content) -> str:
    """Read the reply and stop it if it copies the hidden instructions."""

    hidden_text = build_career_coach_prompt(question="")

    return check_answer(_answer_text(content), hidden_text)


def answer_resume_question(
    question: str,
    resume_context: str,
    job_context: str | None = None,
    analysis_context: str | None = None,
    user_id: int | None = None,
    resume_id: int | None = None
) -> str:
    """
    Answer a resume-related question using the
    Career Coach grounding policy.
    """

    prompt = build_career_coach_prompt(
        question=question,
        resume_context=resume_context,
    )

    model = get_gemini_model()

    response = model.invoke(prompt)

    return _checked(response.content)

def answer_job_question(
    question: str,
    job_context: str,
    resume_context: str | None = None,
) -> str:
    """
    Answer a job-related question using job description context
    and optional resume context.
    """

    prompt = build_career_coach_prompt(
        question=question,
        resume_context=resume_context,
        job_context=job_context,
    )

    model = get_gemini_model()

    response = model.invoke(prompt)

    return _checked(response.content)

def answer_with_resume_rag(
    question: str,
    job_context: str | None = None,
    analysis_context: str | None = None,
    user_id: int | None = None,
    resume_id: int | None = None,
) -> str:
    """
    Answer a Career Coach question using dynamically retrieved
    resume context plus optional JD and analysis context.
    """

    # 1. Retrieve relevant resume chunks
    retrieved_chunks = retrieve_resume_context(
        question,
        user_id=user_id,
        resume_id=resume_id,
    )

    # 2. Build resume context
    resume_context = build_resume_context(
        retrieved_chunks
    )

    # 3. Build Career Coach prompt
    prompt = build_career_coach_prompt(
        question=question,
        resume_context=resume_context,
        job_context=job_context,
        analysis_context=analysis_context,
    )

    # 4. Generate answer
    model = get_gemini_model()

    response = model.invoke(prompt)

    return _checked(response.content)