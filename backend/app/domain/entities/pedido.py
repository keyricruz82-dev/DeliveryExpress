from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass
class Pedido:
    cliente_id: int
    direccion_entrega: str
    total: Decimal
    id: int | None = None
    estado: str = "pendiente"
    fecha_creacion: datetime | None = None
    