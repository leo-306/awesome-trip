import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import auth
from api.routes import chat as chat_router
from api.routes import itinerary as itinerary_router
from api.routes import booking as booking_router
from config.settings import get_settings as _get_settings

_settings = _get_settings()
if _settings.langchain_tracing_v2 and _settings.langchain_api_key:
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = _settings.langchain_api_key
    os.environ["LANGCHAIN_PROJECT"] = _settings.langchain_project

app = FastAPI(title="Awesome Trip API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(chat_router.router, prefix="/api")
app.include_router(itinerary_router.router, prefix="/api")
app.include_router(booking_router.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}
