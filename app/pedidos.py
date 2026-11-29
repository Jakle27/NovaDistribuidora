"""Construcción del pedido a partir de productos ya identificados."""

from app.reglas import (
    CantidadNoConvertible,
    calcular_fecha_entrega,
    calcular_linea,
    calcular_total,
    convertir_cantidad,
    credito_excedido,
)

MOTIVOS_PENDIENTES = {
    "producto_ambiguo",
    "producto_no_existe",
    "agotado_sin_sustituto",
    "cantidad_no_convertible",
}


def construir_pedido(
    catalogo,
    cliente_id,
    fecha_hora,
    solicitudes,
    pendientes=None,
    es_pedido=True,
):
    """
    Cada solicitud contiene sku, cantidad y unidad:
    venta, suelta o docena.

    Las correcciones y exclusiones deben estar resueltas antes de llamar
    esta función. Los productos repetidos se suman.
    """
    cliente = catalogo.cliente(cliente_id)
    pendientes = [dict(p) for p in (pendientes or [])]

    for pendiente in pendientes:
        if pendiente["motivo"] not in MOTIVOS_PENDIENTES:
            raise ValueError("Motivo de pendiente no permitido.")
        opciones = pendiente.get("opciones", [])
        for sku in opciones:
            catalogo.producto(sku)
        pendiente["opciones"] = list(opciones)

    respuesta = {
        "cliente_id": cliente_id,
        "estado": "fuera_de_alcance",
        "lineas": [],
        "total": 0.0,
        "fecha_entrega": None,
        "sustituciones": [],
        "pendientes": [],
        "motivos_revision": [],
        "mensaje_cliente": "",
    }

    if not es_pedido:
        if solicitudes or pendientes:
            raise ValueError(
                "Un mensaje fuera de alcance no puede contener productos."
            )
        respuesta["mensaje_cliente"] = (
            "Gracias por escribirnos. Un asesor puede atender su consulta."
        )
        return respuesta

    # Primero se convierten las cantidades usando el empaque solicitado.
    cantidades = {}
    for solicitud in solicitudes:
        producto = catalogo.producto(solicitud["sku"])
        try:
            cantidad = convertir_cantidad(
                solicitud["cantidad"],
                producto["unidades_por_empaque"],
                solicitud.get("unidad", "venta"),
            )
        except CantidadNoConvertible:
            pendientes.append({
                "motivo": "cantidad_no_convertible",
                "texto": solicitud.get("texto", producto["nombre"]),
                "opciones": [producto["sku"]],
            })
            continue

        sku = producto["sku"]
        cantidades[sku] = cantidades.get(sku, 0) + cantidad

    # Después se resuelven sustituciones y se agrupa el SKU entregado.
    entregables = {}
    sustituciones = []
    for sku, cantidad in cantidades.items():
        producto, sustitucion, pendiente = (
            catalogo.resolver_disponibilidad(sku, cantidad)
        )
        if pendiente:
            pendientes.append(pendiente)
            continue
        if sustitucion:
            sustituciones.append(sustitucion)

        entregado = producto["sku"]
        entregables[entregado] = entregables.get(entregado, 0) + cantidad

    lineas = [
        calcular_linea(catalogo.producto(sku), cantidad, catalogo.escalas)
        for sku, cantidad in entregables.items()
    ]
    total = calcular_total(lineas)
    motivos = list(dict.fromkeys(p["motivo"] for p in pendientes))

    if credito_excedido(cliente, total):
        motivos.append("credito_excedido")

    if not lineas and not motivos:
        raise ValueError(
            "Un pedido debe contener productos o pendientes de revisión."
        )

    fecha = calcular_fecha_entrega(fecha_hora, cliente["dias_visita"])
    estado = "requiere_revision" if motivos else "confirmado"

    respuesta.update({
        "estado": estado,
        "lineas": lineas,
        "total": total,
        "fecha_entrega": fecha,
        "sustituciones": sustituciones,
        "pendientes": pendientes,
        "motivos_revision": motivos,
    })

    # Mensaje calculado: no permite que el LLM invente importes o promesas.
    resumen = "; ".join(
        f'{linea["cantidad"]} × '
        f'{catalogo.producto(linea["sku"])["nombre"]}'
        for linea in lineas
    )
    if estado == "requiere_revision":
        respuesta["mensaje_cliente"] = (
            f"Recibimos su solicitud. "
            f"Total de las líneas calculadas: Q{total:.2f}. "
            "Un asesor revisará los pendientes o el crédito "
            "y confirmará el pedido y la entrega."
        )
    else:
        aviso = (
            " Se aplicaron las sustituciones indicadas."
            if sustituciones else ""
        )
        respuesta["mensaje_cliente"] = (
            f"¡Gracias por su pedido! {resumen}. "
            f"Total: Q{total:.2f}. Entrega: {fecha}.{aviso}"
        )

    return respuesta
