import unittest
import pandas as pd

from app.catalogo import Catalogo, ClienteNoExiste, ProductoNoExiste
from app.reglas import calcular_linea


class PruebasCatalogo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogo = Catalogo()

    def test_cliente_desconocido(self):
        with self.assertRaises(ClienteNoExiste):
            self.catalogo.cliente("NO_EXISTE")

    def test_producto_desconocido(self):
        with self.assertRaises(ProductoNoExiste):
            self.catalogo.producto("NO_EXISTE")

    def test_producto_disponible(self):
        producto, sustitucion, pendiente = (
            self.catalogo.resolver_disponibilidad("B01", 2)
        )
        self.assertEqual(producto["sku"], "B01")
        self.assertIsNone(sustitucion)
        self.assertIsNone(pendiente)

    def test_sustitucion_con_precio_del_entregado(self):
        producto, sustitucion, pendiente = (
            self.catalogo.resolver_disponibilidad("B03", 2)
        )
        self.assertEqual(sustitucion, {
            "sku_solicitado": "B03",
            "sku_entregado": "B02",
            "cantidad": 2,
        })
        self.assertIsNone(pendiente)
        linea = calcular_linea(producto, 2, self.catalogo.escalas)
        self.assertEqual(linea["precio_unitario"], 144)
        self.assertEqual(linea["subtotal"], 288)

    def test_agotado_sin_sustituto(self):
        producto, sustitucion, pendiente = (
            self.catalogo.resolver_disponibilidad("A13", 1)
        )
        self.assertIsNone(producto)
        self.assertIsNone(sustitucion)
        self.assertEqual(pendiente["motivo"], "agotado_sin_sustituto")
        self.assertEqual(pendiente["opciones"], ["A13"])

    def test_habitual_ignora_cancelados_y_fechas_futuras(self):
        # Historial controlado para comprobar la selección.
        catalogo = object.__new__(Catalogo)
        catalogo.clientes = {"C001": {"cliente_id": "C001"}}
        catalogo.historial = pd.DataFrame([
            {
                "pedido_id": "P1", "cliente_id": "C001",
                "fecha_entrega": "2026-11-01", "sku": "B01",
                "cantidad": 2, "estado": "entregado",
            },
            {
                "pedido_id": "P2", "cliente_id": "C001",
                "fecha_entrega": "2026-11-02", "sku": "B02",
                "cantidad": 5, "estado": "cancelado",
            },
            {
                "pedido_id": "P3", "cliente_id": "C001",
                "fecha_entrega": "2026-12-01", "sku": "B04",
                "cantidad": 9, "estado": "entregado",
            },
        ])
        catalogo.historial["fecha_entrega"] = pd.to_datetime(
            catalogo.historial["fecha_entrega"]
        )
        self.assertEqual(
            catalogo.ultimo_pedido_entregado("C001", "2026-11-23"),
            [{"sku": "B01", "cantidad": 2}],
        )


if __name__ == "__main__":
    unittest.main()
