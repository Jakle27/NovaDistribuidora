import unittest

from app.reglas import (
    CantidadNoConvertible,
    calcular_fecha_entrega,
    calcular_linea,
    calcular_total,
    convertir_cantidad,
    credito_excedido,
)


class PruebasReglas(unittest.TestCase):
    def test_conversion_exacta(self):
        self.assertEqual(convertir_cantidad(48, 12, "suelta"), 4)
        self.assertEqual(convertir_cantidad(1, 12, "docena"), 1)
        self.assertEqual(convertir_cantidad(3, 24), 3)

    def test_conversion_inexacta_se_rechaza(self):
        with self.assertRaises(CantidadNoConvertible):
            convertir_cantidad(36, 24, "suelta")

    def test_cantidades_invalidas(self):
        for valor in (0, -1, True, 1.5, "2"):
            with self.subTest(valor=valor):
                with self.assertRaises(ValueError):
                    convertir_cantidad(valor, 12)

    def test_mayor_descuento_por_categoria(self):
        producto = {"sku": "B01", "precio": 120, "categoria": "bebidas"}
        escalas = [
            {"categoria": "bebidas", "cantidad_minima": 10, "descuento_pct": 3},
            {"categoria": "bebidas", "cantidad_minima": 20, "descuento_pct": 5},
            {"categoria": "limpieza", "cantidad_minima": 1, "descuento_pct": 50},
        ]
        linea = calcular_linea(producto, 20, escalas)
        self.assertEqual(linea["descuento_pct"], 5)
        self.assertEqual(linea["subtotal"], 2280)
        self.assertEqual(
            calcular_linea(producto, 9, escalas)["descuento_pct"], 0
        )

    def test_redondeo_mitad_hacia_arriba(self):
        producto = {"sku": "PRUEBA", "precio": "1.005", "categoria": "prueba"}
        self.assertEqual(calcular_linea(producto, 1, [])["subtotal"], 1.01)
        self.assertEqual(
            calcular_total([{"subtotal": 0.1}, {"subtotal": 0.2}]), 0.3
        )

    def test_credito_en_limite_y_excedido(self):
        cliente = {"saldo_pendiente": 100, "limite_credito": 200}
        self.assertFalse(credito_excedido(cliente, 100))
        self.assertTrue(credito_excedido(cliente, 100.01))

    def test_corte_y_visita_estrictamente_posterior(self):
        self.assertEqual(
            calcular_fecha_entrega("2026-11-25T13:59", "jueves"),
            "2026-11-26",
        )
        self.assertEqual(
            calcular_fecha_entrega("2026-11-25T14:00", "jueves"),
            "2026-12-03",
        )

    def test_dias_con_tildes_y_cambio_de_anio(self):
        self.assertEqual(
            calcular_fecha_entrega("2026-11-24T10:00", "miércoles,sábado"),
            "2026-11-25",
        )
        self.assertEqual(
            calcular_fecha_entrega("2026-12-31T10:00", "viernes"),
            "2027-01-01",
        )


if __name__ == "__main__":
    unittest.main()
