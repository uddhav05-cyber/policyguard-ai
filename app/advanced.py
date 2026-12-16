from app.main import app
from app.rag_api import router
app.include_router(router)
