import os
import unittest
from unittest.mock import patch

from app.trazabilidad import registrar_traza


class PruebaRegistroExitoso(unittest.TestCase):
    def test_registra_plan_sin_combinacion_incompatible(self):
        entrada = {"cliente_id": "C001", "mensajes": ["Pedido de prueba"]}
        plan = {"es_pedido": True, "operaciones": []}
        salida = {"estado": "confirmado", "total": 240}
        tokens = {"input_tokens": 10, "output_tokens": 5}

        with (
            patch.dict(os.environ, {
                "MLFLOW_TRACKING_URI": "http://mlflow:5000",
                "OPENROUTER_MODEL": "modelo-de-prueba",
            }),
            patch(
                "app.trazabilidad.mlflow_disponible",
                return_value=True,
            ),
            patch("mlflow.set_tracking_uri"),
            patch("mlflow.set_experiment"),
            patch("mlflow.log_trace", return_value="traza-prueba") as registro,
        ):
            resultado = registrar_traza(
                entrada, plan, salida, tokens, 1000, 250
            )

        self.assertTrue(resultado)
        registro.assert_called_once()
        argumentos = registro.call_args.kwargs

        self.assertEqual(argumentos["request"], entrada)
        self.assertEqual(argumentos["response"], salida)
        self.assertEqual(argumentos["attributes"]["plan"], plan)
        self.assertEqual(argumentos["attributes"]["tokens"], tokens)
        self.assertEqual(argumentos["execution_time_ms"], 250)
        self.assertNotIn("intermediate_outputs", argumentos)


if __name__ == "__main__":
    unittest.main()
