"""Resume una evaluación sin repetir solicitudes al modelo."""

import argparse
import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean

parser = argparse.ArgumentParser()
parser.add_argument("archivo")
parser.add_argument("--total-previsto", type=int, default=84)
args = parser.parse_args()

ruta = Path(args.archivo)
with ruta.open(encoding="utf-8") as archivo:
    registros = [json.loads(linea) for linea in archivo if linea.strip()]

ids = [registro["id"] for registro in registros]
if len(ids) != len(set(ids)):
    raise SystemExit(
        "Hay identificadores repetidos. Se deben revisar los intentos "
        "antes de calcular el resumen."
    )

validos = [r for r in registros if r.get("http") == 200]
correctos = [r for r in validos if r.get("correcto") is True]
latencias = sorted(r["latencia_s"] for r in validos)

resumen = {
    "archivo": str(ruta),
    "casos_previstos": args.total_previsto,
    "casos_intentados": len(registros),
    "respuestas_http_200": len(validos),
    "coincidencias": len(correctos),
    "discrepancias_con_respuesta": [
        r["id"] for r in validos if r.get("correcto") is not True
    ],
    "errores_de_ejecucion": [
        {"id": r["id"], "http": r.get("http"), "error": r.get("error")}
        for r in registros if r.get("http") != 200
    ],
    "coincidencia_sobre_respuestas_200_pct": (
        round(100 * len(correctos) / len(validos), 2)
        if validos else None
    ),
    "latencia_media_http_200_s": (
        round(mean(latencias), 3) if latencias else None
    ),
    "latencia_p95_http_200_s": (
        latencias[math.ceil(0.95 * len(latencias)) - 1]
        if latencias else None
    ),
    "casos_intentados_por_tipo": dict(Counter(
        r["tipo"] for r in registros
    )),
    "evaluacion_completa": len(registros) == args.total_previsto,
    "alcance": (
        "Comparación de campos estructurados. El texto de pendientes "
        "no se compara literalmente. El mensaje al cliente solo se "
        "comprueba como no vacío; su coherencia requiere otra revisión."
    ),
}

salida = ruta.with_name(ruta.stem + "_resumen.json")
salida.write_text(
    json.dumps(resumen, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print(json.dumps(resumen, ensure_ascii=False, indent=2))
print("\nResumen guardado:", salida)
