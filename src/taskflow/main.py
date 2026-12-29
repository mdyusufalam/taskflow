from fastapi import FastAPI

from taskflow.api.v1.router import api_router
from taskflow.core.config import Settings

settings = Settings()
app = FastAPI(title=settings.app_name, version=settings.app_version)

app.include_router(api_router, prefix="/api/v1")


@app.get("/health", summary="Health Check", description="Check the health of the API.")
def health_check():
    """
    Health check endpoint to verify that the API is running.
    Returns a simple JSON response indicating the status of the API.
    """
    return {"status": "healthy"}