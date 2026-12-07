from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.infrastructure.config import settings
from app.infrastructure.database import obtener_sesion
from app.infrastructure.models import UsuarioModel

password_hash = PasswordHash.recommended()
esquema_bearer = HTTPBearer()


def verificar_password(
    password: str,
    password_hash_guardado: str,
) -> bool:
    """Comprueba una contraseña contra su hash almacenado."""
    return password_hash.verify(password, password_hash_guardado)


def generar_password_hash(password: str) -> str:
    """Genera un hash seguro para una contraseña."""
    return password_hash.hash(password)


def crear_access_token(
    usuario_id: int,
    rol: str,
) -> str:
    """Genera un token JWT para un usuario autenticado."""
    if not settings.jwt_secret_key:
        raise RuntimeError("JWT_SECRET_KEY no está configurada.")

    ahora = datetime.now(UTC)

    payload = {
        "sub": str(usuario_id),
        "rol": rol,
        "iat": ahora,
        "exp": ahora + timedelta(
            minutes=settings.jwt_expiration_minutes
        ),
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def verificar_access_token(token: str) -> dict:
    """Verifica la firma y vigencia de un token JWT."""
    if not settings.jwt_secret_key:
        raise RuntimeError("JWT_SECRET_KEY no está configurada.")

    return jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )


def obtener_usuario_token(
    credenciales: HTTPAuthorizationCredentials = Depends(esquema_bearer),
) -> dict:
    """Obtiene y valida los datos del usuario autenticado."""

    try:
        payload = verificar_access_token(credenciales.credentials)

        if not payload.get("sub") or not payload.get("rol"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return payload

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
def obtener_usuario_actual(
    token_data: dict = Depends(obtener_usuario_token),
    sesion: Session = Depends(obtener_sesion),
) -> UsuarioModel:
    """Obtiene el usuario autenticado desde la base de datos."""

    usuario = (
        sesion.query(UsuarioModel)
        .filter(UsuarioModel.id == int(token_data["sub"]))
        .first()
    )

    if usuario is None or not usuario.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El usuario no existe o está inactivo.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return usuario
def requerir_rol(*roles_permitidos: str):
    def verificar_rol(
        usuario: UsuarioModel = Depends(obtener_usuario_actual),
    ) -> UsuarioModel:
        if usuario.rol not in roles_permitidos:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para realizar esta operación.",
            )
        return usuario

    return verificar_rol