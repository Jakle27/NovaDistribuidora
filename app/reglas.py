"""Cálculos de negocio independientes del modelo de lenguaje."""

from datetime import datetime, timedelta, time
from decimal import Decimal, ROUND_HALF_UP
import unicodedata


class CantidadNoConvertible(ValueError):
    """La cantidad no corresponde a empaques completos."""


def entero_positivo(valor):
    if type(valor) is not int or valor <= 0:
        raise ValueError("La cantidad debe ser un entero positivo.")
    return valor


def convertir_cantidad(cantidad, unidades_por_empaque, unidad="venta"):
    """Convierte venta, piezas sueltas o docenas a empaques completos."""
    entero_positivo(cantidad)
    entero_positivo(unidades_por_empaque)

    if unidad == "venta":
        return cantidad
    if unidad not in {"suelta", "docena"}:
        raise ValueError("Unidad no reconocida.")

    piezas = cantidad * (12 if unidad == "docena" else 1)
    empaques, sobrantes = divmod(piezas, unidades_por_empaque)

    if sobrantes or empaques == 0:
        raise CantidadNoConvertible(
            "La cantidad solicitada no forma empaques completos."
        )
    return empaques


def decimal(valor):
    numero = Decimal(str(valor))
    if not numero.is_finite():
        raise ValueError("El valor debe ser finito.")
    return numero


def calcular_linea(producto, cantidad, escalas):
    """Usa exclusivamente el precio y la categoría del catálogo."""
    entero_positivo(cantidad)
    precio = decimal(producto["precio"])
    if precio < 0:
        raise ValueError("El precio no puede ser negativo.")

    descuentos = [Decimal("0")]
    for escala in escalas:
        if (
            escala["categoria"] == producto["categoria"]
            and cantidad >= escala["cantidad_minima"]
        ):
            porcentaje = decimal(escala["descuento_pct"])
            if not 0 <= porcentaje <= 100:
                raise ValueError("Descuento fuera del intervalo permitido.")
            descuentos.append(porcentaje)

    descuento = max(descuentos)
    subtotal = (
        cantidad * precio * (Decimal("1") - descuento / 100)
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return {
        "sku": producto["sku"],
        "cantidad": cantidad,
        "precio_unitario": float(precio),
        "descuento_pct": float(descuento),
        "subtotal": float(subtotal),
    }


def calcular_total(lineas):
    """Suma los subtotales ya redondeados mediante aritmética decimal."""
    return float(sum(
        (decimal(linea["subtotal"]) for linea in lineas),
        Decimal("0"),
    ))


def credito_excedido(cliente, total):
    return (
        decimal(cliente["saldo_pendiente"]) + decimal(total)
        > decimal(cliente["limite_credito"])
    )


def normalizar(texto):
    return "".join(
        letra for letra in unicodedata.normalize("NFD", texto.strip().lower())
        if unicodedata.category(letra) != "Mn"
    )


def calcular_fecha_entrega(fecha_hora, dias_visita):
    """Aplica el corte de las 14:00 y busca una visita posterior."""
    recepcion = datetime.strptime(fecha_hora, "%Y-%m-%dT%H:%M")
    if recepcion.strftime("%Y-%m-%dT%H:%M") != fecha_hora:
        raise ValueError("Formato requerido: YYYY-MM-DDTHH:MM.")

    nombres = [
        "lunes", "martes", "miercoles", "jueves",
        "viernes", "sabado", "domingo",
    ]
    dias = {normalizar(dia) for dia in dias_visita.split(",")}
    if not dias or not dias.issubset(set(nombres)):
        raise ValueError("Los días de visita no son válidos.")

    fecha_base = recepcion.date()
    if recepcion.time() >= time(14, 0):
        fecha_base += timedelta(days=1)

    for salto in range(1, 8):
        candidata = fecha_base + timedelta(days=salto)
        if nombres[candidata.weekday()] in dias:
            return candidata.isoformat()

    raise ValueError("No se encontró una fecha de entrega.")
