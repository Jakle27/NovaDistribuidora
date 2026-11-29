from copy import deepcopy
import unittest

from app.catalogo import Catalogo
from app.operaciones import aplicar_operaciones
from app.pedidos import construir_pedido


class PruebasOperaciones(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogo = Catalogo()

    def aplicar(self, operaciones):
        return aplicar_operaciones(
            self.catalogo, "C001", "2026-11-23T10:00", operaciones
        )

    def test_correccion_reemplaza_y_no_suma(self):
        resultado = self.aplicar([
            {"accion": "agregar", "sku": "B01", "cantidad": 3},
            {"accion": "establecer", "sku": "B01", "cantidad": 5},
        ])
        self.assertEqual(resultado, [
            {"sku": "B01", "cantidad": 5, "unidad": "venta"}
        ])

    def test_exclusion_elimina_solo_el_producto_indicado(self):
        resultado = self.aplicar([
            {"accion": "agregar", "sku": "B01", "cantidad": 2},
            {"accion": "agregar", "sku": "S05", "cantidad": 3},
            {"accion": "quitar", "sku": "S05"},
        ])
        self.assertEqual(resultado, [
            {"sku": "B01", "cantidad": 2, "unidad": "venta"}
        ])

    def test_conversion_antes_de_sumar(self):
        resultado = self.aplicar([
            {
                "accion": "agregar", "sku": "B01",
                "cantidad": 48, "unidad": "suelta",
            },
            {"accion": "agregar", "sku": "B01", "cantidad": 1},
        ])
        self.assertEqual(resultado[0]["cantidad"], 3)

    def test_habitual_con_exclusion_y_agregado(self):
        habitual = self.catalogo.ultimo_pedido_entregado(
            "C001", "2026-11-23"
        )
        self.assertTrue(habitual)
        quitar = habitual[0]["sku"]
        esperado = {
            fila["sku"]: fila["cantidad"] for fila in habitual
        }
        esperado.pop(quitar)
        esperado["B01"] = esperado.get("B01", 0) + 2

        resultado = self.aplicar([
            {"accion": "habitual"},
            {"accion": "quitar", "sku": quitar},
            {"accion": "agregar", "sku": "B01", "cantidad": 2},
        ])
        self.assertEqual(
            {fila["sku"]: fila["cantidad"] for fila in resultado},
            esperado,
        )

    def test_solicitudes_repetidas_no_acumulan_ni_mutan(self):
        operaciones = [
            {"accion": "agregar", "sku": "B01", "cantidad": 2},
            {"accion": "establecer", "sku": "B01", "cantidad": 5},
        ]
        copia = deepcopy(operaciones)
        productos = deepcopy(self.catalogo.productos)
        historial = self.catalogo.historial.copy(deep=True)

        primero = self.aplicar(operaciones)
        segundo = self.aplicar(operaciones)

        self.assertEqual(primero, segundo)
        self.assertEqual(operaciones, copia)
        self.assertEqual(self.catalogo.productos, productos)
        self.assertTrue(self.catalogo.historial.equals(historial))

        pedido1 = construir_pedido(
            self.catalogo, "C001", "2026-11-23T10:00", primero
        )
        pedido2 = construir_pedido(
            self.catalogo, "C001", "2026-11-23T10:00", segundo
        )
        self.assertEqual(pedido1, pedido2)

    def test_accion_desconocida_se_rechaza(self):
        with self.assertRaises(ValueError):
            self.aplicar([{"accion": "cambiar_precio"}])


if __name__ == "__main__":
    unittest.main()
