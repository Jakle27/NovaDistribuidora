import unittest
from unittest.mock import patch

from app.catalogo import Catalogo
from app.esquemas import SolicitudPedido
from app.interpretacion import PlanPedido
from app.servicio import interpretar_pedido


class PruebasServicio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogo = Catalogo()

    def ejecutar(self, operaciones, es_pedido=True):
        solicitud = SolicitudPedido(
            cliente_id="C001",
            fecha_hora="2026-11-23T10:00",
            mensajes=["Mensaje de prueba controlado"],
        )
        plan = PlanPedido.model_validate({
            "es_pedido": es_pedido,
            "operaciones": operaciones,
        })
        with patch(
            "app.servicio.interpretar_plan",
            return_value=(plan, {}),
        ) as modelo:
            resultado = interpretar_pedido(solicitud, self.catalogo)
            modelo.assert_called_once()
        return resultado

    def operacion(self, candidatos, cantidad=2, unidad="venta"):
        return {
            "accion": "agregar",
            "texto": "fragmento de prueba",
            "candidatos": candidatos,
            "cantidad": cantidad,
            "unidad": unidad,
        }

    def test_plan_se_convierte_en_pedido(self):
        resultado = self.ejecutar([
            self.operacion(["B01"], 2),
            self.operacion(["B07"], 3),
        ])
        self.assertEqual(resultado["estado"], "confirmado")
        self.assertEqual(resultado["total"], 420)
        self.assertEqual(resultado["fecha_entrega"], "2026-11-26")

    def test_ambiguo_y_no_existente_requieren_revision(self):
        resultado = self.ejecutar([
            self.operacion(["A06", "A07"]),
            self.operacion([]),
        ])
        self.assertEqual(resultado["estado"], "requiere_revision")
        self.assertEqual(resultado["lineas"], [])
        self.assertEqual(set(resultado["motivos_revision"]), {
            "producto_ambiguo", "producto_no_existe",
        })

    def test_cantidad_inexacta_se_deriva_a_revision(self):
        resultado = self.ejecutar([
            self.operacion(["B01"], 36, "suelta"),
        ])
        self.assertEqual(
            resultado["motivos_revision"], ["cantidad_no_convertible"]
        )
        self.assertEqual(resultado["lineas"], [])

    def test_correccion_resuelve_cantidad_inexacta(self):
        correccion = self.operacion(["B01"], 48, "suelta")
        correccion["accion"] = "establecer"
        resultado = self.ejecutar([
            self.operacion(["B01"], 36, "suelta"),
            correccion,
        ])
        self.assertEqual(resultado["estado"], "confirmado")
        self.assertEqual(resultado["lineas"][0]["cantidad"], 2)
        self.assertEqual(resultado["pendientes"], [])

    def test_consulta_fuera_de_alcance(self):
        resultado = self.ejecutar([], es_pedido=False)
        self.assertEqual(resultado["estado"], "fuera_de_alcance")
        self.assertIsNone(resultado["fecha_entrega"])


if __name__ == "__main__":
    unittest.main()
