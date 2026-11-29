"""Contrato de entrada para interpretar pedidos."""

from datetime import datetime
import re

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictStr,
    field_validator,
)


class SolicitudPedido(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    cliente_id: StrictStr = Field(min_length=1)
    fecha_hora: StrictStr
    mensajes: list[StrictStr] = Field(min_length=1)

    @field_validator("cliente_id")
    @classmethod
    def validar_cliente(cls, valor):
        if not valor.strip():
            raise ValueError("cliente_id no puede estar vacío.")
        # La existencia del cliente se comprueba contra el catálogo.
        return valor

    @field_validator("fecha_hora")
    @classmethod
    def validar_fecha(cls, valor):
        if not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}", valor
        ):
            raise ValueError(
                "Formato requerido: YYYY-MM-DDTHH:MM, hora de Guatemala."
            )
        try:
            datetime.strptime(valor, "%Y-%m-%dT%H:%M")
        except ValueError as error:
            raise ValueError("La fecha o la hora no son válidas.") from error
        return valor

    @field_validator("mensajes")
    @classmethod
    def validar_mensajes(cls, valores):
        if any(not mensaje.strip() for mensaje in valores):
            raise ValueError("Cada mensaje debe contener texto.")
        # Se conserva el contenido y el orden originales.
        return valores


# El contrato de salida también se publica en /docs y valida la respuesta.
from decimal import Decimal
from typing import Literal, Annotated
from pydantic import StrictInt, FiniteFloat, model_validator

Positivo = Annotated[StrictInt, Field(gt=0)]
Dinero = Annotated[FiniteFloat, Field(ge=0)]
Motivo = Literal['producto_ambiguo', 'producto_no_existe', 'agotado_sin_sustituto', 'cantidad_no_convertible', 'credito_excedido']


class LineaRespuesta(BaseModel):
    model_config = ConfigDict(extra='forbid')
    sku: StrictStr
    cantidad: Positivo
    precio_unitario: Dinero
    descuento_pct: Annotated[FiniteFloat, Field(ge=0, le=100)]
    subtotal: Dinero


class SustitucionRespuesta(BaseModel):
    model_config = ConfigDict(extra='forbid')
    sku_solicitado: StrictStr
    sku_entregado: StrictStr
    cantidad: Positivo


class PendienteRespuesta(BaseModel):
    model_config = ConfigDict(extra='forbid')
    motivo: Literal['producto_ambiguo', 'producto_no_existe', 'agotado_sin_sustituto', 'cantidad_no_convertible']
    texto: StrictStr
    opciones: list[StrictStr]


class RespuestaPedido(BaseModel):
    model_config = ConfigDict(extra='forbid')
    cliente_id: StrictStr
    estado: Literal['confirmado', 'requiere_revision', 'fuera_de_alcance']
    lineas: list[LineaRespuesta]
    total: Dinero
    fecha_entrega: str | None
    sustituciones: list[SustitucionRespuesta]
    pendientes: list[PendienteRespuesta]
    motivos_revision: list[Motivo]
    mensaje_cliente: Annotated[StrictStr, Field(min_length=1)]

    @model_validator(mode='after')
    def coherencia(self):
        suma=sum((Decimal(str(l.subtotal)) for l in self.lineas),Decimal(0))
        if suma != Decimal(str(self.total)):
            raise ValueError('El total no coincide con los subtotales.')
        if self.fecha_entrega is not None:
            from datetime import date
            if date.fromisoformat(self.fecha_entrega).isoformat()!=self.fecha_entrega:
                raise ValueError('Fecha de entrega inválida.')
        if self.estado=='confirmado' and (not self.lineas or self.pendientes or self.motivos_revision):
            raise ValueError('Un pedido confirmado requiere líneas y ninguna revisión.')
        if self.estado=='requiere_revision' and not (self.pendientes or self.motivos_revision):
            raise ValueError('Falta el motivo de revisión.')
        if self.estado=='fuera_de_alcance' and (self.lineas or self.total or self.fecha_entrega or self.pendientes or self.motivos_revision or self.sustituciones):
            raise ValueError('Fuera de alcance no admite datos de pedido.')
        if self.estado!='fuera_de_alcance' and self.fecha_entrega is None:
            raise ValueError('Falta la fecha de entrega.')
        return self
