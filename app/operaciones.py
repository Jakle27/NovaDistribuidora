"""Aplicación ordenada de operaciones identificadas en los mensajes."""

from app.reglas import convertir_cantidad


def aplicar_operaciones(catalogo, cliente_id, fecha_hora, operaciones):
    """
    Devuelve solicitudes en unidades de venta.

    Acciones admitidas:
    - habitual: recuperar el último pedido entregado.
    - agregar: sumar una cantidad.
    - establecer: reemplazar una cantidad por corrección explícita.
    - quitar: eliminar un producto.

    La disponibilidad se resuelve después, al construir el pedido.
    """
    catalogo.cliente(cliente_id)
    cantidades = {}

    for operacion in operaciones:
        accion = operacion["accion"]

        if accion == "habitual":
            # Se interpreta como una base de pedido, no como una suma
            # repetida si el cliente reitera "lo de siempre".
            cantidades = {
                fila["sku"]: fila["cantidad"]
                for fila in catalogo.ultimo_pedido_entregado(
                    cliente_id, fecha_hora[:10]
                )
            }
            if not cantidades:
                raise ValueError(
                    "No existe un pedido entregado para recuperar."
                )
            continue

        if accion not in {"agregar", "establecer", "quitar"}:
            raise ValueError(f"Acción no permitida: {accion}")

        sku = operacion["sku"]
        producto = catalogo.producto(sku)

        if accion == "quitar":
            cantidades.pop(sku, None)
            continue

        cantidad = convertir_cantidad(
            operacion["cantidad"],
            producto["unidades_por_empaque"],
            operacion.get("unidad", "venta"),
        )

        if accion == "establecer":
            cantidades[sku] = cantidad
        else:
            cantidades[sku] = cantidades.get(sku, 0) + cantidad

    return [
        {"sku": sku, "cantidad": cantidad, "unidad": "venta"}
        for sku, cantidad in cantidades.items()
    ]
