from copy import deepcopy
import unittest

from pydantic import ValidationError

from app.esquemas import SolicitudPedido


class PruebasEsquemas(unittest.TestCase):
    def entrada(self):
        return {
            "cliente_id": "C001",
            "fecha_hora": "2026-11-23T15:20",
            "mensajes": [
                "Buenas",
                "3 de kola 600",
                "No, mejor que sean 5",
            ],
        }

    def test_conserva_mensajes_y_orden(self):
        entrada = self.entrada()
        copia = deepcopy(entrada)
        solicitud = SolicitudPedido.model_validate(entrada)
        self.assertEqual(solicitud.mensajes, entrada["mensajes"])
        self.assertEqual(entrada, copia)

    def test_campos_obligatorios(self):
        for campo in self.entrada():
            with self.subTest(campo=campo):
                entrada = self.entrada()
                del entrada[campo]
                with self.assertRaises(ValidationError):
                    SolicitudPedido.model_validate(entrada)

    def test_mensajes_invalidos(self):
        for mensajes in ([], [""], ["   "], [None], [12], "un pedido"):
            with self.subTest(mensajes=mensajes):
                entrada = self.entrada()
                entrada["mensajes"] = mensajes
                with self.assertRaises(ValidationError):
                    SolicitudPedido.model_validate(entrada)

    def test_fechas_invalidas(self):
        for fecha in (
            "23/11/2026 15:20",
            "2026-02-30T10:00",
            "2026-11-23T24:00",
            "2026-11-23T15:20:00",
            "2026-11-23T15:20Z",
            "2026-1-3T5:20",
        ):
            with self.subTest(fecha=fecha):
                entrada = self.entrada()
                entrada["fecha_hora"] = fecha
                with self.assertRaises(ValidationError):
                    SolicitudPedido.model_validate(entrada)

    def test_cliente_invalido(self):
        for cliente in ("", "   ", 1, True, None):
            with self.subTest(cliente=cliente):
                entrada = self.entrada()
                entrada["cliente_id"] = cliente
                with self.assertRaises(ValidationError):
                    SolicitudPedido.model_validate(entrada)

    def test_campos_extra_se_rechazan(self):
        entrada = self.entrada()
        entrada["precio_autorizado"] = 1
        with self.assertRaises(ValidationError):
            SolicitudPedido.model_validate(entrada)


if __name__ == "__main__":
    unittest.main()
