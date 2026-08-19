"""Health check endpoint for monitoring service availability."""

from fastapi import APIRouter, status

health_router = APIRouter(
    prefix="/health",
    tags=["health"],
)


@health_router.get("", status_code=status.HTTP_200_OK)
async def health_check() -> dict[str, str]:
    """Lightweight health check endpoint."""
    return {"status": "ok"}
