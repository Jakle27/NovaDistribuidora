"""Comprueba el motor y la API con MLflow detenido, sin consultar el LLM."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.interpretacion import PlanPedido
from app.main import app

plan = PlanPedido.model_validate({
    "es_pedido": True,
    "operaciones": [{
        "accion": "agregar",
        "texto": "2 fardos de kola 600",
        "candidatos": ["B01"],
        "cantidad": 2,
        "unidad": "venta",
    }],
})

# Solo se simula el LLM. El catálogo, motor y conexión a MLflow son reales.
with (
    patch("app.servicio.interpretar_plan", return_value=(plan, {})),
    TestClient(app) as cliente,
):
    salud = cliente.get("/health")
    print("Salud:", salud.status_code, salud.json(), flush=True)
    assert salud.status_code == 200
    assert salud.json()["estado"] == "degradado"
    assert "MLflow" in salud.json()["motivo"]

    respuesta = cliente.post(
        "/v1/pedidos/interpretar",
        json={
            "cliente_id": "C001",
            "fecha_hora": "2026-11-23T10:00",
            "mensajes": ["2 fardos de kola 600"],
        },
    )
    print("Pedido:", respuesta.status_code, respuesta.json(), flush=True)
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "confirmado"
    assert respuesta.json()["total"] == 240

print("Interrupción real de MLflow: prueba correcta.")
print("El LLM fue simulado; no se realizaron llamadas a OpenRouter.")
