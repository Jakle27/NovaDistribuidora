import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.catalogo import Catalogo
from app.main import app, obtener_catalogo, InterpreteNoDisponible
from app.pedidos import construir_pedido


class PruebasAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogo = Catalogo()

    def setUp(self):
        app.dependency_overrides[obtener_catalogo] = lambda: self.catalogo
        self.cliente = TestClient(app)

    def tearDown(self):
        self.cliente.close()
        app.dependency_overrides.clear()

    def entrada(self):
        return {
            "cliente_id": "C001",
            "fecha_hora": "2026-11-23T10:00",
            "mensajes": ["Mándeme 2 fardos de kola 600"],
        }

    def test_pedido_valido_200_con_motor_real(self):
        def interprete(solicitud, catalogo):
            return construir_pedido(
                catalogo,
                solicitud.cliente_id,
                solicitud.fecha_hora,
                [{"sku": "B01", "cantidad": 2}],
            )

        with patch("app.main.obtener_interprete", return_value=interprete):
            respuesta = self.cliente.post(
                "/v1/pedidos/interpretar", json=self.entrada()
            )

        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertEqual(datos["estado"], "confirmado")
        self.assertEqual(datos["total"], 240)
        self.assertEqual(datos["fecha_entrega"], "2026-11-26")
        self.assertEqual(datos["lineas"][0]["sku"], "B01")
        self.assertEqual(set(datos), {
            "cliente_id", "estado", "lineas", "total", "fecha_entrega",
            "sustituciones", "pendientes", "motivos_revision",
            "mensaje_cliente",
        })

    def test_cliente_desconocido_404_sin_llamar_interprete(self):
        entrada = self.entrada()
        entrada["cliente_id"] = "NO_EXISTE"
        with patch("app.main.obtener_interprete") as interprete:
            respuesta = self.cliente.post(
                "/v1/pedidos/interpretar", json=entrada
            )
        self.assertEqual(respuesta.status_code, 404)
        interprete.assert_not_called()

    def test_entrada_invalida_422_sin_llamar_interprete(self):
        with patch("app.main.obtener_interprete") as interprete:
            for cambio in (
                {"mensajes": []},
                {"fecha_hora": "2026-02-30T10:00"},
                {"mensajes": ["   "]},
            ):
                with self.subTest(cambio=cambio):
                    entrada = {**self.entrada(), **cambio}
                    respuesta = self.cliente.post(
                        "/v1/pedidos/interpretar", json=entrada
                    )
                    self.assertEqual(respuesta.status_code, 422)
                    self.assertTrue(respuesta.json()["detail"])
        interprete.assert_not_called()

    def test_interprete_no_disponible_503(self):
        with patch(
            "app.main.obtener_interprete",
            side_effect=InterpreteNoDisponible("Intérprete no disponible."),
        ):
            respuesta = self.cliente.post(
                "/v1/pedidos/interpretar", json=self.entrada()
            )
        self.assertEqual(respuesta.status_code, 503)

    def test_salud_degradada_200(self):
        with (
            patch("app.main.obtener_catalogo", return_value=self.catalogo),
            patch(
                "app.main.obtener_interprete",
                side_effect=InterpreteNoDisponible("No disponible."),
            ),
        ):
            respuesta = self.cliente.get("/health")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json()["estado"], "degradado")
        self.assertTrue(respuesta.json()["motivo"])


if __name__ == "__main__":
    unittest.main()
