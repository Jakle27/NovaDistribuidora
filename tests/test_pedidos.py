import unittest

from app.catalogo import Catalogo
from app.pedidos import construir_pedido


class PruebasPedidos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogo = Catalogo()

    def pedido(self, solicitudes, **opciones):
        return construir_pedido(
            self.catalogo,
            "C001",
            "2026-11-23T10:00",
            solicitudes,
            **opciones,
        )

    def test_suma_repetidos_antes_del_descuento(self):
        resultado = self.pedido([
            {"sku": "B01", "cantidad": 6},
            {"sku": "B01", "cantidad": 4},
        ])
        self.assertEqual(resultado["estado"], "confirmado")
        self.assertEqual(len(resultado["lineas"]), 1)
        self.assertEqual(resultado["lineas"][0]["cantidad"], 10)
        self.assertEqual(resultado["lineas"][0]["descuento_pct"], 3)
        self.assertEqual(resultado["total"], 1164)

    def test_sustitucion_agrupa_producto_entregado(self):
        resultado = self.pedido([
            {"sku": "B03", "cantidad": 2},
            {"sku": "B02", "cantidad": 1},
        ])
        self.assertEqual(len(resultado["lineas"]), 1)
        self.assertEqual(resultado["lineas"][0]["sku"], "B02")
        self.assertEqual(resultado["lineas"][0]["cantidad"], 3)
        self.assertEqual(resultado["total"], 432)
        self.assertEqual(resultado["sustituciones"][0]["cantidad"], 2)

    def test_conversion_inexacta_no_promete_producto(self):
        resultado = self.pedido([
            {"sku": "B01", "cantidad": 36, "unidad": "suelta"},
        ])
        self.assertEqual(resultado["estado"], "requiere_revision")
        self.assertEqual(resultado["lineas"], [])
        self.assertEqual(resultado["total"], 0)
        self.assertIn(
            "cantidad_no_convertible", resultado["motivos_revision"]
        )

    def test_ambiguo_conserva_opcion_agotada(self):
        resultado = self.pedido([], pendientes=[{
            "motivo": "producto_ambiguo",
            "texto": "aceite",
            "opciones": ["A06", "A07"],
        }])
        self.assertEqual(resultado["estado"], "requiere_revision")
        self.assertEqual(
            resultado["pendientes"][0]["opciones"], ["A06", "A07"]
        )
        self.assertEqual(resultado["sustituciones"], [])

    def test_credito_excedido_conserva_lineas(self):
        resultado = self.pedido([
            {"sku": "B01", "cantidad": 100},
        ])
        self.assertEqual(resultado["estado"], "requiere_revision")
        self.assertIn("credito_excedido", resultado["motivos_revision"])
        self.assertEqual(resultado["pendientes"], [])
        self.assertEqual(resultado["lineas"][0]["cantidad"], 100)

    def test_fuera_de_alcance(self):
        resultado = self.pedido([], es_pedido=False)
        self.assertEqual(resultado["estado"], "fuera_de_alcance")
        self.assertEqual(resultado["lineas"], [])
        self.assertEqual(resultado["total"], 0)
        self.assertIsNone(resultado["fecha_entrega"])


if __name__ == "__main__":
    unittest.main()
