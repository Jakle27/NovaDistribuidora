"""Evaluación reproducible por HTTP con resultados por caso."""

import argparse
import json
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def normalizar(campo, valor):
    if campo == "lineas":
        return sorted(valor, key=lambda fila: fila["sku"])
    if campo == "motivos_revision":
        return sorted(valor)
    if campo == "sustituciones":
        return sorted(
            valor,
            key=lambda fila: (
                fila["sku_solicitado"], fila["sku_entregado"]
            ),
        )
    if campo == "pendientes":
        # Se evalúan motivo y opciones. El fragmento textual puede variar.
        return sorted(
            (
                fila["motivo"],
                tuple(sorted(fila.get("opciones", []))),
            )
            for fila in valor
        )
    return valor


parser = argparse.ArgumentParser()
parser.add_argument("--todos", action="store_true")
parser.add_argument("--base-url", default="http://127.0.0.1:8000")
parser.add_argument("--salida", default="evidencia/evaluacion_muestra_v1.jsonl")
parser.add_argument("--ids", nargs="+")
parser.add_argument("--continuar-desde", nargs="+")
parser.add_argument("--casos", default="insumos/ejemplos/mensajes_dev.jsonl")
parser.add_argument("--limite", type=int, default=0)
parser.add_argument("--pausa", type=float, default=4)
args = parser.parse_args()
if args.limite < 0 or args.pausa < 0:
    parser.error("Límite y pausa deben ser no negativos.")

ruta = Path(args.casos)
with ruta.open(encoding="utf-8-sig") as archivo:
    casos = [json.loads(linea) for linea in archivo if linea.strip()]

# Muestra explícita: unidades, fuera de alcance, ambigüedad,
# audio, crédito, habitual, correcciones y varios mensajes.
ids = {"D001", "D002", "D003", "D004", "D010", "D012", "D020", "D073"}
seleccion = casos if args.todos else [
    caso for caso in casos if caso["id"] in ids
]

if args.ids:
    seleccion = [caso for caso in casos if caso["id"] in set(args.ids)]
    if len(seleccion) != len(set(args.ids)):
        raise SystemExit("Algún identificador solicitado no existe.")

if args.continuar_desde:
    previos = []
    for nombre in args.continuar_desde:
        with Path(nombre).open(encoding="utf-8") as archivo:
            previos.extend(json.loads(linea) for linea in archivo if linea.strip())

    # Conservar todos los casos con respuesta HTTP 200,
    # incluidos los incorrectos. No se sustituyen por nuevos intentos.
    completados = {
        caso["id"] for caso in previos if caso.get("http") == 200
    }
    seleccion = [
        caso for caso in seleccion if caso["id"] not in completados
    ]
    print("Casos pendientes de ejecutar:", len(seleccion), flush=True)

if args.limite:
    seleccion = seleccion[:args.limite]
if not seleccion:
    raise SystemExit("No hay casos pendientes para la selección indicada.")

salida = Path(args.salida)
salida.parent.mkdir(parents=True, exist_ok=True)
if salida.exists():
    raise SystemExit(
        f"Ya existe {salida}. Usa --salida con otro nombre para conservarla."
    )

correctos = 0
resultados = []

with salida.open("x", encoding="utf-8") as archivo:
    for indice, caso in enumerate(seleccion, start=1):
        print(
            f"[{indice}/{len(seleccion)}] {caso['id']} — {caso['tipo']}",
            flush=True,
        )

        solicitud = Request(
            args.base_url.rstrip("/") + "/v1/pedidos/interpretar",
            data=json.dumps(caso["entrada"]).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        inicio = time.perf_counter()
        resultado = {
            "id": caso["id"],
            "tipo": caso["tipo"],
            "esperado": caso["esperado"],
        }

        try:
            with urlopen(solicitud, timeout=120) as respuesta:
                obtenido = json.load(respuesta)
                resultado["http"] = respuesta.status

            diferencias = []
            for campo, esperado in caso["esperado"].items():
                try:
                    coincide = normalizar(
                        campo, obtenido[campo]
                    ) == normalizar(campo, esperado)
                except (KeyError, TypeError, ValueError):
                    coincide = False

                if not coincide:
                    diferencias.append(campo)

            if obtenido.get("cliente_id") != caso["entrada"]["cliente_id"]:
                diferencias.append("cliente_id")
            if not obtenido.get("mensaje_cliente", "").strip():
                diferencias.append("mensaje_cliente")

            resultado.update({
                "obtenido": obtenido,
                "campos_diferentes": diferencias,
                "correcto": not diferencias,
            })
        except HTTPError as error:
            resultado.update({
                "http": error.code,
                "correcto": False,
                "error": error.read().decode("utf-8", errors="replace"),
            })
        except (URLError, TimeoutError, OSError, ValueError) as error:
            resultado.update({
                "correcto": False,
                "error": type(error).__name__,
            })

        resultado["latencia_s"] = round(
            time.perf_counter() - inicio, 3
        )
        correctos += int(resultado["correcto"])
        resultados.append(resultado)
        archivo.write(json.dumps(resultado, ensure_ascii=False) + "\n")
        archivo.flush()

        print(
            f"  {'CORRECTO' if resultado['correcto'] else 'REVISAR'}"
            f" | {resultado['latencia_s']} s"
            f" | diferencias: {resultado.get('campos_diferentes', [])}",
            flush=True,
        )

        # Evitar continuar una evaluación con autenticación o límites fallidos.
        if resultado.get("http") in (401, 402, 429, 503):
            print(
                "Evaluación detenida por error de servicio. "
                "Los resultados anteriores quedaron guardados.",
                flush=True,
            )
            break

        if indice < len(seleccion):
            time.sleep(args.pausa)

print(f"\nCasos completados: {len(resultados)}/{len(seleccion)}")
print(f"Casos correctos: {correctos}/{len(resultados)}")
print("Archivo:", salida)
print(
    "Esta evaluación compara campos estructurados; "
    "el contenido del mensaje al cliente requiere revisión adicional."
)
