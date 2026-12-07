
from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError

from app.infrastructure.database import comprobar_conexion

router = APIRouter(tags=["Sistema"])


@router.get("/health")
def health_check():
    """Mantiene el endpoint de salud existente."""
    return {
        "status": "ok",
        "service": "delivery-express-api",
        "message": "La API está funcionando.",
    }


@router.get("/health/live")
def liveness():
    """Comprueba que el proceso de la API está funcionando."""
    return {
        "status": "alive",
        "service": "delivery-express-api",
    }


@router.get("/health/ready")
def readiness():
    """Comprueba que la API puede acceder a PostgreSQL."""
    try:
        database = comprobar_conexion()

        return {
            "status": "ready",
            "service": "delivery-express-api",
            "database": "connected",
            "database_name": database,
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "status": "not_ready",
                "service": "delivery-express-api",
                "database": "disconnected",
            },
        ) from None