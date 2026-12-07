from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.adapters.api.schemas.catalogo import (
    CategoriaCrear,
    CategoriaRespuesta,
    ProductoActualizar,
    ProductoCrear,
    ProductoRespuesta,
)
from app.infrastructure.database import obtener_sesion
from app.infrastructure.models import (
    CategoriaModel,
    DetallePedidoModel,
    ProductoModel,
    UsuarioModel,
)
from app.infrastructure.security import requerir_rol

router = APIRouter(tags=["Catálogo"])

@router.delete("/productos/{producto_id}")
def eliminar_producto(
    producto_id: int,
    sesion: Session = Depends(obtener_sesion),
    usuario: UsuarioModel = Depends(requerir_rol("administrador")),
):
    producto = (
        sesion.query(ProductoModel)
        .filter(ProductoModel.id == producto_id)
        .first()
    )

    if producto is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El producto no existe.",
        )

    tiene_pedidos = (
        sesion.query(DetallePedidoModel)
        .filter(DetallePedidoModel.producto_id == producto_id)
        .first()
    )

    if tiene_pedidos:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "No se puede eliminar este producto porque "
                "está asociado a pedidos anteriores."
            ),
        )

    try:
        sesion.delete(producto)
        sesion.commit()

        return {
            "mensaje": "Producto eliminado correctamente."
        }

    except SQLAlchemyError as error:
        sesion.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No fue posible eliminar el producto.",
        ) from error

# CATEGORÍAS 
@router.get("/categorias", response_model=list[CategoriaRespuesta])
def listar_categorias(
    sesion: Session = Depends(obtener_sesion), 
):
    try:
        return (
            sesion.query(CategoriaModel)
            .filter(CategoriaModel.activa.is_(True))
            .order_by(CategoriaModel.nombre.asc())
            .all()
        )
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No fue posible consultar las categorías.",
        ) from error

@router.post(
    "/categorias",
    response_model=CategoriaRespuesta,
    status_code=status.HTTP_201_CREATED,
)
def crear_categoria(
    datos: CategoriaCrear,
    sesion: Session = Depends(obtener_sesion),
    usuario: UsuarioModel = Depends(requerir_rol("administrador")),
):
    nueva_categoria = CategoriaModel(
        nombre=datos.nombre.strip(),
        descripcion=datos.descripcion,
    )

    if not nueva_categoria.nombre:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El nombre de la categoría es obligatorio.",
        )

    try:
        sesion.add(nueva_categoria)
        sesion.commit()
        sesion.refresh(nueva_categoria)
        return nueva_categoria
    except IntegrityError as error:
        sesion.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una categoría con ese nombre.",
        ) from error
    except SQLAlchemyError as error:
        sesion.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No fue posible guardar la categoría.",
        ) from error

# PRODUCTOS 
@router.get("/productos", response_model=list[ProductoRespuesta])
def listar_productos(
    categoria_id: int | None = None,
    sesion: Session = Depends(obtener_sesion),
):
    try:
        consulta = (
            sesion.query(ProductoModel)
            .join(CategoriaModel)
            .filter(
                ProductoModel.disponible.is_(True),
                CategoriaModel.activa.is_(True),
            )
        )

        if categoria_id is not None:
            consulta = consulta.filter(
                ProductoModel.categoria_id == categoria_id
            )

        return consulta.order_by(ProductoModel.nombre.asc()).all()

    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No fue posible consultar los productos.",
        ) from error

@router.get(
    "/productos/admin",
    response_model=list[ProductoRespuesta],
)
def listar_todos_productos(
    sesion: Session = Depends(obtener_sesion),
    usuario: UsuarioModel = Depends(requerir_rol("administrador")),
):
    try:
        return (
            sesion.query(ProductoModel)
            .order_by(ProductoModel.nombre.asc())
            .all()
        )
    except SQLAlchemyError as error:
        print("ERROR AL CONSULTAR PRODUCTOS ADMIN:", repr(error))
        sesion.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No fue posible consultar los productos para administración.",
        ) from error

@router.post(
    "/productos",
    response_model=ProductoRespuesta,
    status_code=status.HTTP_201_CREATED,
)
def crear_producto(
    datos: ProductoCrear,
    sesion: Session = Depends(obtener_sesion),
    usuario: UsuarioModel = Depends(requerir_rol("administrador")),
):
    categoria = (
        sesion.query(CategoriaModel)
        .filter(
            CategoriaModel.id == datos.categoria_id,
            CategoriaModel.activa.is_(True),
        )
        .first()
    )

    if categoria is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La categoría no existe o está inactiva.",
        )

    nuevo_producto = ProductoModel(
    categoria_id=datos.categoria_id,
    nombre=datos.nombre.strip(),
    descripcion=datos.descripcion,
    precio=datos.precio,
    imagen_url=datos.imagen_url,
    disponible=datos.disponible,
    )
    if not nuevo_producto.nombre:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El nombre del producto es obligatorio.",
        )

    try:
        sesion.add(nuevo_producto)
        sesion.commit()
        sesion.refresh(nuevo_producto)
        return nuevo_producto
    except SQLAlchemyError as error:
        sesion.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No fue posible guardar el producto.",
        ) from error


@router.patch(
    "/productos/{producto_id}",
    response_model=ProductoRespuesta,
)
def actualizar_producto(
    producto_id: int,
    datos: ProductoActualizar,
    sesion: Session = Depends(obtener_sesion),
    usuario: UsuarioModel = Depends(requerir_rol("administrador")),
):
    producto = (
        sesion.query(ProductoModel)
        .filter(ProductoModel.id == producto_id)
        .first()
    )

    if producto is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El producto no existe.",
        )

    cambios = datos.model_dump(exclude_unset=True)

    if not cambios:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Debes proporcionar al menos un campo para actualizar.",
        )

    if "categoria_id" in cambios:
        categoria = (
            sesion.query(CategoriaModel)
            .filter(
                CategoriaModel.id == cambios["categoria_id"],
                CategoriaModel.activa.is_(True),
            )
            .first()
        )

        if categoria is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="La categoría no existe o está inactiva.",
            )

    try:
        for campo, valor in cambios.items():
            setattr(producto, campo, valor)

        sesion.commit()
        sesion.refresh(producto)
        return producto

    except SQLAlchemyError as error:
        sesion.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No fue posible actualizar el producto.",
        ) from error
