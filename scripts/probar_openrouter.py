"""Prueba mínima de conexión y respuesta estructurada."""

import json
import os
import time

from langchain_openai import ChatOpenAI
from pydantic import BaseModel, ConfigDict


class InterpretacionPrueba(BaseModel):
    model_config = ConfigDict(extra="forbid")
    es_pedido: bool
    cantidad: int
    producto: str


def ejecutar():
    modelo = os.environ["OPENROUTER_MODEL"]
    if not modelo.endswith(":free"):
        raise ValueError(
            "Esta prueba solo permite un identificador terminado en :free."
        )

    llm = ChatOpenAI(
        model=modelo,
        api_key=os.environ["OPENROUTER_API_KEY"],
        base_url=os.environ["OPENROUTER_BASE_URL"],
        temperature=0,
        timeout=60,
        max_retries=0,
        max_tokens=512,
        extra_body={"provider": {"require_parameters": True}},
    )

    interprete = llm.with_structured_output(
        InterpretacionPrueba,
        method="json_schema",
        strict=True,
        include_raw=True,
    )

    inicio = time.perf_counter()
    resultado = interprete.invoke([
        (
            "system",
            "Extrae si el mensaje contiene un pedido, su cantidad y el "
            "nombre del producto. No calcules precios ni inventes datos.",
        ),
        ("human", "Buenas, mándeme 2 fardos de kola 600."),
    ])
    segundos = time.perf_counter() - inicio

    if resultado["parsing_error"] or resultado["parsed"] is None:
        raise ValueError("El modelo no devolvió la estructura requerida.")

    datos = resultado["parsed"]
    if not datos.es_pedido or datos.cantidad != 2:
        raise ValueError("La interpretación no coincide con la prueba.")

    print("Conexión y validación estructurada: correctas")
    print("Modelo:", modelo)
    print(json.dumps(datos.model_dump(), ensure_ascii=False, indent=2))
    print(f"Latencia: {segundos:.2f} segundos")
    print(
        "Tokens:",
        json.dumps(resultado["raw"].usage_metadata or {}, ensure_ascii=False),
    )


if __name__ == "__main__":
    try:
        ejecutar()
    except Exception as error:
        # Evitar imprimir detalles de solicitudes o credenciales.
        print("Prueba no completada.")
        print("Tipo de error:", type(error).__name__)
        estado = getattr(error, "status_code", None)
        if estado is not None:
            print("Código HTTP:", estado)
        raise SystemExit(1)
