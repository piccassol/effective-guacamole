"""
Health check endpoints.
"""
from fastapi import APIRouter, status
from sqlalchemy import text

from app.api.deps import SessionDep


router = APIRouter()


@router.get("/live", status_code=status.HTTP_200_OK)
async def liveness():
    """
    Liveness probe - returns 200 if the server is running.
    Used by Kubernetes/load balancers to check if the service is alive.
    """
    return {"status": "alive"}


@router.get("/ready", status_code=status.HTTP_200_OK)
async def readiness(session: SessionDep):
    """
    Readiness probe - returns 200 if all dependencies are connected.
    Used by Kubernetes/load balancers to check if the service is ready to receive traffic.
    """
    checks = {
        "database": False,
    }
    
    # Check database connection
    try:
        await session.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception:
        pass
    
    all_healthy = all(checks.values())
    
    return {
        "status": "ready" if all_healthy else "degraded",
        "checks": checks,
    }


@router.get("/", status_code=status.HTTP_200_OK)
async def health():
    """Simple health check."""
    return {"status": "healthy"}
