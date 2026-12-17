from app.main import app
from app.rag_api import router
from app.audit_api import router as audit_router
app.include_router(router)
app.include_router(audit_router)

from pathlib import Path
from fastapi.staticfiles import StaticFiles
app.mount("/workspace", StaticFiles(directory=Path(__file__).resolve().parent.parent / "web", html=True), name="workspace")
