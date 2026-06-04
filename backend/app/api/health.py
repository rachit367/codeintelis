"""Health check endpoint."""

from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check():
    """Simple health check returning 200 OK."""
    return {"status": "healthy", "service": "CodeIntelis API"}
