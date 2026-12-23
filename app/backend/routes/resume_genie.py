from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)
import logging
from backend.services.rate_limit import genie_limit
from backend.services.rate_limit import cover_letter_limit
from fastapi.responses import FileResponse

from backend.services.pdf_storage import find_user_pdf
from sqlalchemy.orm import Session
from backend.services.session_dependency import require_session_id
from backend.schemas.resume_genie import (
    ResumeGenieRequest,
)

from backend.services.resume_genie_service import (
    run_complete_resume_genie,
)

from backend.services.db_dependency import (
    get_db,
)


router = APIRouter(
    prefix="/api/resume-genie",
    tags=["Resume Genie"],
)


@router.post("/run", dependencies=[Depends(genie_limit)])
def run_resume_genie_endpoint(
    request: ResumeGenieRequest,
    session_id: str = Depends(require_session_id),
    db: Session = Depends(get_db),
):
    """
    Run the complete Resume Genie workflow
    using existing Resume and Job records,
    and persist the resulting application.
    """

    try:

        from database.repositories import (
            get_user_by_session_id,
        )

        user = get_user_by_session_id(
            db=db,
            session_id=session_id,
        )

        if user is None:
            raise HTTPException(
                status_code=404,
                detail="Session not found.",
            )

        result = (
            run_complete_resume_genie(
                db=db,
                user_id=user.id,
                resume_id=request.resume_id,
                job_id=request.job_id,
                section_order=request.section_order,
                removed_sections=request.removed_sections,
                removed_projects=request.removed_projects,
            )
        )

        return {
            "user_id": result[
                "user_id"
            ],
            "application_id": result[
                "application_id"
            ],
            "resume_id": result[
                "resume_id"
            ],
            "job_id": result[
                "job_id"
            ],
            "analysis": (
                result[
                    "analysis"
                ].model_dump()
            ),
            "tailored_resume": (
                result[
                    "tailored_resume"
                ].model_dump()
            ),
            "validation": result[
                "validation"
            ],
            "ats": result[
                "ats"
            ],
            "pdf": result[
                "pdf"
            ],
        }

    except HTTPException:
        raise

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception:
        logging.exception("Resume Genie workflow failed")
        raise HTTPException(
            status_code=500,
            detail="Resume Genie workflow failed.",
        )

@router.get("/download/{pdf_name}")
def download_tailored_pdf(
    pdf_name: str,
    session_id: str = Depends(require_session_id),
    db: Session = Depends(get_db),
):
    """
    Download a tailored resume PDF that belongs to the
    current session user.
    """

    from database.repositories import get_user_by_session_id

    user = get_user_by_session_id(
        db=db,
        session_id=session_id,
    )

    pdf_path = (
        find_user_pdf(user_id=user.id, pdf_name=pdf_name)
        if user is not None
        else None
    )

    # Same answer for "no user", "bad name" and "not yours".
    if pdf_path is None:
        raise HTTPException(
            status_code=404,
            detail="File not found.",
        )

    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=pdf_name,
    )