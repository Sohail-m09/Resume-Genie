from pathlib import Path
from backend.services.rate_limit import job_upload_limit
from guards.errors import GuardBlocked
from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
)
from backend.services.session_dependency import require_session_id
from sqlalchemy.orm import Session

from backend.schemas.requests import (
    JobTextRequest,
)

from backend.services.job_service import (
    process_job_text,
    process_job_pdf,
)

from backend.services.file_service import (
    validate_pdf_file,
    save_upload,
    cleanup_upload,
)

from backend.services.db_dependency import (
    get_db,
)

from database.services.guest_session import (
    get_or_create_guest_user,
)


router = APIRouter(
    prefix="/api/job",
    tags=["Job Description"],
)


@router.post("/text", dependencies=[Depends(job_upload_limit)])
def upload_job_text(
    request: JobTextRequest,
    session_id: str = Depends(require_session_id),
    db: Session = Depends(get_db),
):
    """
    Process and persist a pasted job description.
    """

    try:

        user = get_or_create_guest_user(
            db=db,
            session_id=session_id,
        )

        result = process_job_text(
            db=db,
            user_id=user.id,
            job_text=request.job_text,
        )

        return {
            "user_id": user.id,
            "job_id": result["job"].id,
            "job_description": (
                result[
                    "job_description"
                ].model_dump()
            ),
        }

    except GuardBlocked as exc:
        raise HTTPException(status_code=400, detail=exc.message)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Job description processing failed.",
        )


@router.post("/pdf", dependencies=[Depends(job_upload_limit)])
async def upload_job_pdf(
    file: UploadFile = File(...),
    session_id: str = Depends(require_session_id),
    db: Session = Depends(get_db),
):
    """
    Upload, process, and persist a job-description PDF.
    """

    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail=(
                "Only PDF job-description files "
                "are supported."
            ),
        )


    content = await file.read()

    validate_pdf_file(
        filename=file.filename,
        content_type=file.content_type,
        content=content,
    )

    file_path = save_upload(
        content=content,
        filename=file.filename,
    )

    safe_filename = file_path.name

    try:

        user = get_or_create_guest_user(
            db=db,
            session_id=session_id,
        )

        result = process_job_pdf(
            db=db,
            user_id=user.id,
            file_path=str(file_path),
        )

        return {
            "filename": safe_filename,
            "user_id": user.id,
            "job_id": result["job"].id,
            "job_description": (
                result[
                    "job_description"
                ].model_dump()
            ),
        }

    except HTTPException:
        raise

    except GuardBlocked as exc:
        raise HTTPException(status_code=400, detail=exc.message)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Job description processing failed.",
        )

    finally:

        cleanup_upload(str(file_path))


@router.get("/list")
def get_user_jobs(
    session_id: str = Depends(require_session_id),
    db: Session = Depends(get_db),
):
    """
    Retrieve all job descriptions belonging to the current session user.
    """

    try:

        from database.repositories import (
            get_user_by_session_id,
            get_jobs_by_user,
        )

        user = get_user_by_session_id(
            db=db,
            session_id=session_id,
        )

        if user is None:
            return {
                "user_id": None,
                "jobs": [],
            }

        jobs = get_jobs_by_user(
            db=db,
            user_id=user.id,
        )

        return {
            "user_id": user.id,
            "jobs": [
                {
                    "job_id": job.id,
                    "job_title": job.job_title,
                    "company": job.company,
                    "source_type": job.source_type,
                    "created_at": job.created_at,
                }
                for job in jobs
            ],
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve job descriptions.",
        )