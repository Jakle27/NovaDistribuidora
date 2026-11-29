"""Integra la interpretación estructurada con las reglas comerciales."""

from app.interpretacion import interpretar_plan
from app.operaciones import aplicar_operaciones
from app.pedidos import construir_pedido
from app.reglas import CantidadNoConvertible, convertir_cantidad


def ejecutar_plan(solicitud, catalogo, plan, verificar_ambiguedad=None):
    import os
    from app.ambiguedad import verificar_plan

    if verificar_ambiguedad is None:
        verificar_ambiguedad = os.environ.get("LLM_VARIANTE", "verificada") == "verificada"
    if verificar_ambiguedad:
        plan = verificar_plan(plan, catalogo)
    catalogo.cliente(solicitud.cliente_id)
    operaciones = []
    pendientes = []

    for op in plan.operaciones:
        if op.accion == "habitual":
            operaciones.append({"accion": "habitual"})
            continue

        # Validación adicional antes de utilizar identificadores del LLM.
        for sku in op.candidatos:
            catalogo.producto(sku)

        if not op.candidatos:
            pendientes.append({
                "motivo": "producto_no_existe",
                "texto": op.texto,
                "opciones": [],
            })
            continue

        if len(op.candidatos) > 1:
            pendientes.append({
                "motivo": "producto_ambiguo",
                "texto": op.texto,
                "opciones": list(op.candidatos),
            })
            continue

        sku = op.candidatos[0]

        if op.accion == "quitar":
            pendientes = [
                p for p in pendientes
                if p["opciones"] != [sku]
            ]
            operaciones.append({"accion": "quitar", "sku": sku})
            continue

        producto = catalogo.producto(sku)
        try:
            cantidad = convertir_cantidad(
                op.cantidad,
                producto["unidades_por_empaque"],
                op.unidad,
            )
        except CantidadNoConvertible:
            if op.accion == "establecer":
                operaciones.append({"accion": "quitar", "sku": sku})
            pendientes.append({
                "motivo": "cantidad_no_convertible",
                "texto": op.texto,
                "opciones": [sku],
            })
            continue

        if op.accion == "establecer":
            pendientes = [
                p for p in pendientes
                if p["opciones"] != [sku]
            ]

        operaciones.append({
            "accion": op.accion,
            "sku": sku,
            "cantidad": cantidad,
            "unidad": "venta",
        })

    solicitudes = aplicar_operaciones(
        catalogo,
        solicitud.cliente_id,
        solicitud.fecha_hora,
        operaciones,
    )

    return construir_pedido(
        catalogo,
        solicitud.cliente_id,
        solicitud.fecha_hora,
        solicitudes,
        pendientes=pendientes,
        es_pedido=plan.es_pedido,
    )


def interpretar_pedido(solicitud, catalogo):
    import logging
    import time
    from app.trazabilidad import registrar_traza, registrar_fallo

    inicio_ms = int(time.time() * 1000)
    inicio = time.perf_counter()
    plan = None

    try:
        plan, tokens = interpretar_plan(solicitud, catalogo)
        respuesta = ejecutar_plan(solicitud, catalogo, plan)
    except Exception as error:
        duracion_ms = int((time.perf_counter() - inicio) * 1000)
        try:
            registrar_fallo(
                solicitud.model_dump(),
                type(error).__name__,
                inicio_ms,
                duracion_ms,
                plan.model_dump() if plan is not None else None,
            )
        except Exception:
            logging.getLogger(__name__).warning(
                "Falló el registro; se conserva el error original."
            )
        raise

    duracion_ms = int((time.perf_counter() - inicio) * 1000)
    registrar_traza(
        solicitud.model_dump(),
        plan.model_dump(),
        respuesta,
        tokens,
        inicio_ms,
        duracion_ms,
    )
    return respuesta
