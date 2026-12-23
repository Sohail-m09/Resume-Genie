from pathlib import Path
from backend.services.rate_limit import resume_upload_limit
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

from backend.services.db_dependency import (
    get_db,
)

from database.services.guest_session import (
    get_or_create_guest_user,
)

from backend.services.resume_service import (
    process_uploaded_resume,
)

from backend.services.file_service import (
    validate_pdf_file,
    save_upload,
    cleanup_upload,
)


router = APIRouter(
    prefix="/api/resume",
    tags=["Resume"],
)


@router.post("/upload", dependencies=[Depends(resume_upload_limit)])
async def upload_resume(
    file: UploadFile = File(...),
    session_id: str = Depends(require_session_id),
    db: Session = Depends(get_db),
):
    """
    Upload and process a resume PDF for a guest session.
    """

    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF resume files are supported.",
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

        result = process_uploaded_resume(
            db=db,
            file_path=str(file_path),
            user_id=user.id,
        )

        return {
            "filename": safe_filename,
            "user_id": user.id,
            "resume_id": result["resume_id"],
            "chunk_count": result["chunk_count"],
            "resume": (
                result["resume"].model_dump()
            ),
        }

    except HTTPException:
        raise

    except GuardBlocked as exc:
        cleanup_upload(str(file_path))
        raise HTTPException(status_code=400, detail=exc.message)

    except Exception:
        cleanup_upload(str(file_path))
        raise HTTPException(
            status_code=500,
            detail="Resume processing failed.",
        )


@router.get("/list")
def get_user_resumes(
    session_id: str = Depends(require_session_id),
    db: Session = Depends(get_db),
):
    """
    Retrieve all resumes belonging to the current session user.
    """

    try:

        from database.repositories import (
            get_user_by_session_id,
            get_resumes_by_user,
        )

        user = get_user_by_session_id(
            db=db,
            session_id=session_id,
        )

        if user is None:
            return {
                "user_id": None,
                "resumes": [],
            }

        resumes = get_resumes_by_user(
            db=db,
            user_id=user.id,
        )

        return {
            "user_id": user.id,
            "resumes": [
                {
                    "resume_id": resume.id,
                    "filename": resume.filename,
                    "summary": resume.summary,
                    "created_at": resume.created_at,
                }
                for resume in resumes
            ],
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve resumes.",
        )