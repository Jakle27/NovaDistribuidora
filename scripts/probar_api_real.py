"""Evalúa un pedido completo por HTTP contra el ejemplo oficial D079."""

import json
import os
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ruta = Path("insumos/ejemplos/mensajes_dev.jsonl")
with ruta.open(encoding="utf-8-sig") as archivo:
    casos = [json.loads(linea) for linea in archivo if linea.strip()]

caso = next(caso for caso in casos if caso["id"] == "D079")
puerto = os.environ.get("API_PORT", "8000")
base = f"http://127.0.0.1:{puerto}"

# Esperar al servidor sin realizar llamadas de generación.
for intento in range(30):
    try:
        with urlopen(f"{base}/health", timeout=3) as respuesta:
            salud = json.load(respuesta)
        break
    except OSError:
        time.sleep(1)
else:
    raise SystemExit("La API no respondió dentro del plazo de arranque.")

print("Salud inicial:", salud)

solicitud = Request(
    f"{base}/v1/pedidos/interpretar",
    data=json.dumps(caso["entrada"]).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)

inicio = time.perf_counter()
try:
    with urlopen(solicitud, timeout=90) as respuesta:
        resultado = json.load(respuesta)
        print("HTTP:", respuesta.status)
except HTTPError as error:
    print("HTTP:", error.code)
    print(error.read().decode("utf-8"))
    raise SystemExit(1)

print(f"Latencia completa: {time.perf_counter() - inicio:.2f} segundos")
print(json.dumps(resultado, ensure_ascii=False, indent=2))

diferencias = []
for campo, esperado in caso["esperado"].items():
    obtenido = resultado.get(campo)

    if campo == "lineas":
        esperado = sorted(esperado, key=lambda fila: fila["sku"])
        obtenido = sorted(obtenido or [], key=lambda fila: fila["sku"])

    if obtenido != esperado:
        diferencias.append(campo)

if resultado.get("cliente_id") != caso["entrada"]["cliente_id"]:
    diferencias.append("cliente_id")
if not resultado.get("mensaje_cliente", "").strip():
    diferencias.append("mensaje_cliente")

if diferencias:
    raise SystemExit(
        "Campos que difieren del resultado esperado: "
        + ", ".join(diferencias)
    )

print("Pedido completo D079: coincide con la respuesta oficial.")
