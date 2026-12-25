from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import router
from backend.core.settings import (
    API_VERSION,
    API_PREFIX,
    ALLOWED_ORIGINS,
)


app = FastAPI(
    title="NexusData Intelligence API",
    description=(
        "Read-only integration API for the NexusData "
        "Data Engineering and AI platform."
    ),
    version=API_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["Accept", "Content-Type"],
)

app.include_router(router, prefix=API_PREFIX)


@app.get("/", tags=["System"])
def root():
    return {
        "application": "NexusData Intelligence API",
        "version": API_VERSION,
        "documentation": "/docs",
        "health": f"{API_PREFIX}/health",
    }
