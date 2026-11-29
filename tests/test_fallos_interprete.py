import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch, Mock

from app.catalogo import Catalogo
from app.esquemas import SolicitudPedido
from app.servicio import interpretar_pedido
from app.trazabilidad import registrar_fallo


class PruebasFallosInterprete(unittest.TestCase):
    def solicitud(self):
        return SolicitudPedido(
            cliente_id="C001",
            fecha_hora="2026-11-23T10:00",
            mensajes=["Dos fardos de kola 600"],
        )

    def test_error_del_interprete_se_registra_y_se_conserva(self):
        error_original = ValueError("Respuesta simulada inválida")
        with (
            patch(
                "app.servicio.interpretar_plan",
                side_effect=error_original,
            ),
            patch("app.trazabilidad.registrar_fallo") as registro,
        ):
            with self.assertRaises(ValueError) as recibido:
                interpretar_pedido(self.solicitud(), Catalogo())

        self.assertIs(recibido.exception, error_original)
        registro.assert_called_once()
        self.assertEqual(registro.call_args.args[1], "ValueError")
        self.assertIsNone(registro.call_args.args[4])

    def test_mlflow_no_reemplaza_error_original(self):
        error_original = TimeoutError("Tiempo agotado simulado")
        with (
            patch(
                "app.servicio.interpretar_plan",
                side_effect=error_original,
            ),
            patch(
                "app.trazabilidad.registrar_fallo",
                side_effect=OSError("Tracking interrumpido"),
            ),
        ):
            with self.assertRaises(TimeoutError) as recibido:
                interpretar_pedido(self.solicitud(), Catalogo())

        self.assertIs(recibido.exception, error_original)

    def test_traza_fallida_termina_con_estado_error(self):
        cliente = Mock()
        cliente.start_trace.return_value = SimpleNamespace(
            request_id="traza-simulada"
        )

        with (
            patch.dict(os.environ, {
                "MLFLOW_TRACKING_URI": "http://mlflow:5000",
            }),
            patch(
                "app.trazabilidad.mlflow_disponible",
                return_value=True,
            ),
            patch("mlflow.set_tracking_uri"),
            patch(
                "mlflow.set_experiment",
                return_value=SimpleNamespace(experiment_id="1"),
            ),
            patch("mlflow.MlflowClient", return_value=cliente),
        ):
            resultado = registrar_fallo(
                {"cliente_id": "C001"}, "TimeoutError", 1000, 250
            )

        self.assertEqual(resultado, "traza-simulada")
        self.assertEqual(
            cliente.end_trace.call_args.kwargs["status"], "ERROR"
        )
        self.assertFalse(
            cliente.end_trace.call_args.kwargs["outputs"]["pedido_confirmado"]
        )


if __name__ == "__main__":
    unittest.main()
