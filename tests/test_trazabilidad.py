import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.catalogo import Catalogo
from app.interpretacion import PlanPedido
from app.main import app
from app.servicio import interpretar_pedido
from app.esquemas import SolicitudPedido
from app.trazabilidad import registrar_traza


class PruebasTrazabilidad(unittest.TestCase):
    def test_fallo_de_conexion_no_propaga_error(self):
        with (
            patch.dict(os.environ, {
                "MLFLOW_TRACKING_URI": "http://mlflow:5000",
            }),
            patch(
                "app.trazabilidad.mlflow_disponible",
                side_effect=OSError("Interrupción simulada"),
            ),
        ):
            registrado = registrar_traza({}, {}, {}, {}, 1, 1)
        self.assertFalse(registrado)

    def test_pedido_se_devuelve_con_mlflow_interrumpido(self):
        catalogo = Catalogo()
        solicitud = SolicitudPedido(
            cliente_id="C001",
            fecha_hora="2026-11-23T10:00",
            mensajes=["2 fardos de kola 600"],
        )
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
        with (
            patch.dict(os.environ, {
                "MLFLOW_TRACKING_URI": "http://mlflow:5000",
            }),
            patch(
                "app.servicio.interpretar_plan",
                return_value=(plan, {}),
            ),
            patch(
                "app.trazabilidad.mlflow_disponible",
                return_value=False,
            ),
        ):
            resultado = interpretar_pedido(solicitud, catalogo)

        self.assertEqual(resultado["estado"], "confirmado")
        self.assertEqual(resultado["total"], 240)

    def test_salud_refleja_interrupcion_mlflow(self):
        with (
            patch("app.main.obtener_catalogo"),
            patch("app.main.obtener_interprete"),
            patch(
                "app.trazabilidad.mlflow_disponible",
                return_value=False,
            ),
            TestClient(app) as cliente,
        ):
            respuesta = cliente.get("/health")

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json()["estado"], "degradado")
        self.assertIn("MLflow", respuesta.json()["motivo"])


if __name__ == "__main__":
    unittest.main()
