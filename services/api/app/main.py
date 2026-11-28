from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routes.auth import router as auth_router
from app.routes.profiles import router as profiles_router
from app.routes.skills import router as skills_router
from app.routes.experiences import router as experiences_router
from app.routes.projects import router as projects_router
from app.routes.evidence import router as evidence_router
from app.routes.claims import router as claims_router
from app.routes.audit import router as audit_router\nfrom app.routes.verification import router as verification_router
from app.routes.health import router as health_router


app = FastAPI(title="Atlas API", version="0.1.0", description="Professional Economy Infrastructure")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health_router)
app.include_router(auth_router)
app.include_router(profiles_router)
app.include_router(skills_router)
app.include_router(experiences_router)
app.include_router(projects_router)
app.include_router(evidence_router)
app.include_router(claims_router)
app.include_router(audit_router)\napp.include_router(verification_router)
