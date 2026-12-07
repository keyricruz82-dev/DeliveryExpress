import logging
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.adapters.api.schemas.auth import (
    LoginRequest,
    RegistroRequest,
    TokenRespuesta,
    UsuarioAutenticado,
)
from app.infrastructure.database import obtener_sesion
from app.infrastructure.models import UsuarioModel
from app.infrastructure.security import (
    crear_access_token,
    generar_password_hash,
    obtener_usuario_actual,
    verificar_password,
)

logger = logging.getLogger("app")

router = APIRouter(prefix="/auth", tags=["Autenticación"])

@router.post("/login", response_model=TokenRespuesta)
def iniciar_sesion(
    datos: LoginRequest,
    sesion: Session = Depends(obtener_sesion),
):
    usuario = (
        sesion.query(UsuarioModel)
        .filter(UsuarioModel.correo == datos.correo)
        .first()
    )

    if (
        usuario is None
        or not usuario.activo
        or not verificar_password(
            datos.password,
            usuario.password_hash,
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = crear_access_token(
        usuario_id=usuario.id,
        rol=usuario.rol,
    )

    return TokenRespuesta(
        access_token=access_token,
        usuario=UsuarioAutenticado(
            id=usuario.id,
            nombre=usuario.nombre,
            correo=usuario.correo,
            rol=usuario.rol,
        ),
    )
@router.post(
    "/registro",
    response_model=UsuarioAutenticado,
    status_code=status.HTTP_201_CREATED,
)
def registrar_usuario(
    datos: RegistroRequest,
    sesion: Session = Depends(obtener_sesion),
):
    correo = datos.correo.lower()

    usuario_existente = (
        sesion.query(UsuarioModel)
        .filter(UsuarioModel.correo == correo)
        .first()
    )

    if usuario_existente:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Este correo ya está registrado.",
        )

    nuevo_usuario = UsuarioModel(
    nombre=datos.nombre.strip(),
    correo=correo,
    password_hash=generar_password_hash(datos.password),
    rol="cliente",
    activo=True,
    fecha_creacion=datetime.now(UTC),)

    try:
        sesion.add(nuevo_usuario)
        sesion.commit()
        sesion.refresh(nuevo_usuario)

        return UsuarioAutenticado(
            id=nuevo_usuario.id,
            nombre=nuevo_usuario.nombre,
            correo=nuevo_usuario.correo,
            rol=nuevo_usuario.rol,
        )
        
    except Exception as error:
        sesion.rollback()

        logger.exception(
            "Error al registrar usuario. Correlation ID: %s",
            getattr(sesion, "correlation_id", None),
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No fue posible completar el registro.",
        ) from error
        
        
@router.get("/me", response_model=UsuarioAutenticado)
def obtener_perfil( usuario: UsuarioModel = Depends(obtener_usuario_actual),):
     """Devuelve los datos del usuario autenticado."""
     return usuario