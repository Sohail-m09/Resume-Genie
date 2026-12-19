from fastapi import FastAPI

from backend.routes.health import router as health_router
from backend.routes.resume import router as resume_router
from backend.routes.job_api import router as job_router
from backend.routes.career_coach import router as career_coach_router
from backend.routes.resume_genie import router as resume_genie_router
from backend.routes.history import router as history_router
from backend.routes.cover_letter import router as cover_letter_router

app = FastAPI(
    title="Resume Genie API",
    description="Backend API for the Resume Genie application.",
    version="1.0.0",
)

# NOTE: The path-based routes (analysis, tailored-resume, ats, pdf)
# were removed on purpose. They accepted file paths from the caller.
# The app now uses only ID-based routes that check session ownership.

app.include_router(health_router)
app.include_router(resume_router)
app.include_router(job_router)
app.include_router(career_coach_router)
app.include_router(cover_letter_router)
app.include_router(resume_genie_router)
app.include_router(history_router)