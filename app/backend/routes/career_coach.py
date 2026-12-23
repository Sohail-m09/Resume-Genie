from backend.services.session_dependency import require_session_id
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)
from backend.services.rate_limit import coach_limit
from guards.errors import GuardBlocked
from sqlalchemy.orm import Session

from backend.services.db_dependency import (
    get_db,
)

from backend.schemas.career_coach import (
    CareerCoachRequest,
)

from backend.services.career_coach_service import (
    ask_career_coach,
)

from database.repositories import (
    get_user_by_session_id,
)


router = APIRouter(
    prefix="/api/career-coach",
    tags=["Career Coach"],
)


@router.post("/ask", dependencies=[Depends(coach_limit)])
def ask_career_coach_endpoint(
    request: CareerCoachRequest,
    session_id: str = Depends(require_session_id),
    db: Session = Depends(get_db),
):
    """
    Ask the Resume Genie Career Coach using
    a selected saved resume and job.
    """

    try:

        # --------------------------------------------------
        # 1. Resolve the current guest user
        # --------------------------------------------------

        user = get_user_by_session_id(
            db=db,
            session_id=session_id,
        )

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="Session not found.",
            )

        # --------------------------------------------------
        # 2. Ask Career Coach service
        # --------------------------------------------------

        answer = ask_career_coach(
            db=db,
            user_id=user.id,
            resume_id=request.resume_id,
            job_id=request.job_id,
            question=request.question,
        )

        return {
            "question": request.question,
            "answer": answer,
        }

    except HTTPException:
        raise

    except GuardBlocked as exc:
        # The coach politely declines; show it as a normal answer.
        return {
            "question": request.question,
            "answer": exc.message,
            "blocked": True,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Career Coach failed.",
        )