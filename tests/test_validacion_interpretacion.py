import unittest

from pydantic import ValidationError

from app.catalogo import Catalogo, ProductoNoExiste
from app.esquemas import SolicitudPedido
from app.interpretacion import PlanPedido
from app.servicio import ejecutar_plan


class PruebasValidacionInterpretacion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogo = Catalogo()

    def operacion(self):
        return {
            "accion": "agregar",
            "texto": "2 de kola 600",
            "candidatos": ["B01"],
            "cantidad": 2,
            "unidad": "venta",
        }

    def plan(self, operacion):
        return PlanPedido.model_validate({
            "es_pedido": True,
            "operaciones": [operacion],
        })

    def test_cantidad_invalida_del_llm(self):
        for cantidad in (-1, 0, True, 2.5, "2"):
            with self.subTest(cantidad=cantidad):
                operacion = self.operacion()
                operacion["cantidad"] = cantidad
                with self.assertRaises(ValidationError):
                    self.plan(operacion)

    def test_precio_inventado_no_es_campo_admitido(self):
        operacion = self.operacion()
        operacion["precio"] = 1
        with self.assertRaises(ValidationError):
            self.plan(operacion)

    def test_accion_no_permitida(self):
        operacion = self.operacion()
        operacion["accion"] = "cambiar_descuento"
        with self.assertRaises(ValidationError):
            self.plan(operacion)

    def test_candidatos_repetidos_se_rechazan(self):
        operacion = self.operacion()
        operacion["candidatos"] = ["B01", "B01"]
        with self.assertRaises(ValidationError):
            self.plan(operacion)

    def test_sku_inventado_no_llega_al_pedido(self):
        operacion = self.operacion()
        operacion["candidatos"] = ["SKU_INVENTADO"]
        solicitud = SolicitudPedido(
            cliente_id="C001",
            fecha_hora="2026-11-23T10:00",
            mensajes=["2 de un producto"],
        )

        with self.assertRaises(ProductoNoExiste):
            ejecutar_plan(solicitud, self.catalogo, self.plan(operacion))

    def test_plan_fuera_de_alcance_no_admite_productos(self):
        with self.assertRaises(ValidationError):
            PlanPedido.model_validate({
                "es_pedido": False,
                "operaciones": [self.operacion()],
            })

    def test_naranjitas_ambiguas_no_se_confirman(self):
        solicitud = SolicitudPedido(
            cliente_id="C007",
            fecha_hora="2026-12-05T14:04",
            mensajes=["Buenas tardes, necesito 5 harina mazorca y naranjitas"],
        )
        plan = PlanPedido.model_validate({
            "es_pedido": True,
            "operaciones": [
                {
                    "accion": "agregar",
                    "texto": "5 harina mazorca",
                    "candidatos": ["A08"],
                    "cantidad": 5,
                    "unidad": "venta",
                },
                {
                    "accion": "agregar",
                    "texto": "naranjitas",
                    "candidatos": ["B04", "B05"],
                    "cantidad": 1,
                    "unidad": "venta",
                },
            ],
        })

        resultado = ejecutar_plan(solicitud, self.catalogo, plan)

        self.assertEqual(resultado["estado"], "requiere_revision")
        self.assertEqual(resultado["total"], 882)
        self.assertEqual(
            [linea["sku"] for linea in resultado["lineas"]], ["A08"]
        )
        self.assertEqual(
            resultado["pendientes"][0]["opciones"], ["B04", "B05"]
        )


if __name__ == "__main__":
    unittest.main()
