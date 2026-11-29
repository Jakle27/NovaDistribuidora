"""Prueba de interpretación con un ejemplo oficial, sin calcular el pedido."""

import json
import time
from pathlib import Path

from app.catalogo import Catalogo
from app.esquemas import SolicitudPedido
from app.interpretacion import interpretar_plan

catalogo = Catalogo()
ruta = catalogo.raiz / "ejemplos/mensajes_dev.jsonl"

with ruta.open(encoding="utf-8-sig") as archivo:
    casos = [json.loads(linea) for linea in archivo if linea.strip()]

caso = next(caso for caso in casos if caso["id"] == "D079")
solicitud = SolicitudPedido.model_validate(caso["entrada"])

inicio = time.perf_counter()
plan, tokens = interpretar_plan(solicitud, catalogo)

print("Caso:", caso["id"])
print("Mensajes:", solicitud.mensajes)
print(json.dumps(plan.model_dump(), ensure_ascii=False, indent=2))
print(f"Latencia: {time.perf_counter() - inicio:.2f} segundos")
print("Tokens:", json.dumps(tokens, ensure_ascii=False))

# Comprueba las cantidades identificadas para este caso sencillo.
obtenido = [
    (op.accion, op.candidatos, op.cantidad, op.unidad)
    for op in plan.operaciones
]
esperado = [
    ("agregar", ["B01"], 2, "venta"),
    ("agregar", ["B07"], 3, "venta"),
]

if not plan.es_pedido or obtenido != esperado:
    raise SystemExit("La interpretación no coincide con el caso D079.")

print("Interpretación D079: correcta.")
