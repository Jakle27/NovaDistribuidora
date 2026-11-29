"""Estos casos usan planes controlados: no miden la comprensión del LLM."""
import json
import unittest
from pathlib import Path
from pydantic import ValidationError
from app.catalogo import Catalogo
from app.esquemas import SolicitudPedido, RespuestaPedido
from app.interpretacion import PlanPedido
from app.servicio import ejecutar_plan
from app.evaluacion import diferencias

class PruebasCasosPropiosMotor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogo=Catalogo()

    def op(self,sku,cantidad,accion='agregar',unidad='venta'):
        return dict(accion=accion,texto='fragmento controlado',candidatos=[sku],cantidad=cantidad,unidad=unidad)

    def test_ocho_casos_propios_con_planes_controlados(self):
        ruta=Path(__file__).resolve().parents[1]/'evaluacion/casos_propios.jsonl'
        # El volumen de tests también puede montarse sin evaluacion/.
        if not ruta.exists():
            ruta=self.catalogo.raiz.parent/'evaluacion/casos_propios.jsonl'
        if not ruta.exists():
            self.skipTest('Montar evaluacion/ para ejecutar esta prueba de casos propios.')
        planes={
            'P001':[self.op('B01',2)],'P002':[self.op('B01',36,unidad='suelta')],
            'P003':[self.op('B07',1)],'P004':[self.op('B07',1)],
            'P005':[self.op('B01',2),self.op('S05',3),self.op('B01',1,'establecer'),self.op('S05',None,'quitar',None)],
            'P006':[dict(accion='agregar',texto='cerveza',candidatos=[],cantidad=2,unidad='venta')],
            'P007':[], 'P008':[self.op('B01',20)],
        }
        for l in ruta.read_text().splitlines():
            caso=json.loads(l)
            with self.subTest(id=caso['id']):
                solicitud=SolicitudPedido.model_validate(caso['entrada'])
                plan=PlanPedido.model_validate(dict(es_pedido=caso['id']!='P007',operaciones=planes[caso['id']]))
                salida=ejecutar_plan(solicitud,self.catalogo,plan,True)
                RespuestaPedido.model_validate(salida)
                self.assertEqual(diferencias(caso['esperado'],salida),[])

    def test_salida_total_inconsistente_se_rechaza(self):
        solicitud=SolicitudPedido(cliente_id='C001',fecha_hora='2026-11-23T10:00',mensajes=['pedido'])
        plan=PlanPedido.model_validate(dict(es_pedido=True,operaciones=[self.op('B01',2)]))
        salida=ejecutar_plan(solicitud,self.catalogo,plan,True);salida['total']=1
        with self.assertRaises(ValidationError):
            RespuestaPedido.model_validate(salida)

    def test_mensaje_confirmado_coincide_con_importe_y_fecha(self):
        solicitud=SolicitudPedido(cliente_id='C001',fecha_hora='2026-11-23T10:00',mensajes=['pedido'])
        plan=PlanPedido.model_validate(dict(es_pedido=True,operaciones=[self.op('B01',2)]))
        salida=ejecutar_plan(solicitud,self.catalogo,plan,True)
        self.assertIn('Q240.00',salida['mensaje_cliente'])
        self.assertIn(salida['fecha_entrega'],salida['mensaje_cliente'])

    def test_mensaje_revision_no_confirma_entrega(self):
        solicitud=SolicitudPedido(cliente_id='C001',fecha_hora='2026-11-23T10:00',mensajes=['pedido'])
        op=self.op('A06',2);op['candidatos']=['A06','A07']
        plan=PlanPedido.model_validate(dict(es_pedido=True,operaciones=[op]))
        salida=ejecutar_plan(solicitud,self.catalogo,plan,True)
        self.assertIn('Un asesor',salida['mensaje_cliente'])
        self.assertNotIn('Entrega:',salida['mensaje_cliente'])
