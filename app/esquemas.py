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
