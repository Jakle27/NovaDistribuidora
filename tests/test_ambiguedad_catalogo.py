import unittest
from app.catalogo import Catalogo
from app.esquemas import SolicitudPedido
from app.interpretacion import PlanPedido
from app.ambiguedad import candidatos_genericos, verificar_plan
from app.servicio import ejecutar_plan

class PruebasAmbiguedadCatalogo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogo = Catalogo()

    def plan(self, texto, sku='B04', accion='agregar', cantidad=1, unidad='venta'):
        return PlanPedido.model_validate({'es_pedido': True, 'operaciones': [dict(accion=accion,texto=texto,candidatos=[sku],cantidad=cantidad,unidad=unidad)]})

    def test_d028_revisa_presentacion_omitida_aunque_llm_elija(self):
        solicitud=SolicitudPedido(cliente_id='C007',fecha_hora='2026-12-05T14:04',mensajes=['5 harina mazorca y naranjitas'])
        plan=self.plan('naranjitas')
        plan.operaciones.insert(0,self.plan('5 harina mazorca','A08',cantidad=5).operaciones[0])
        base=ejecutar_plan(solicitud,self.catalogo,plan,False)
        guardado=ejecutar_plan(solicitud,self.catalogo,plan,True)
        self.assertEqual(base['total'],992)
        self.assertEqual(guardado['total'],882)
        self.assertEqual(guardado['estado'],'requiere_revision')
        self.assertEqual(guardado['pendientes'][0]['opciones'],['B04','B05'])

    def test_pasta_cruza_categorias(self):
        self.assertEqual(candidatos_genericos('pasta: 2',self.catalogo),['A09','A10','P03'])
        self.assertEqual(candidatos_genericos('2 de pasta',self.catalogo),['A09','A10','P03'])

    def test_presentacion_explicita_no_se_expande(self):
        self.assertEqual(candidatos_genericos('3 de naranjita 600',self.catalogo),[])
        self.assertEqual(verificar_plan(self.plan('naranjita 600'),self.catalogo).operaciones[0].candidatos,['B04'])

    def test_quintal_identifica_presentacion(self):
        self.assertEqual(
            candidatos_genericos("arroz quintal: 2", self.catalogo), []
        )

    def test_plan_original_no_muta(self):
        plan=self.plan('naranjitas');copia=plan.model_dump()
        verificar_plan(plan,self.catalogo)
        self.assertEqual(plan.model_dump(),copia)

    def test_aceite_conserva_agotado(self):
        self.assertEqual(candidatos_genericos('2 cajas de aceite',self.catalogo),['A06','A07'])

    def test_correccion_inexacta_no_conserva_cantidad_anterior(self):
        solicitud=SolicitudPedido(cliente_id='C001',fecha_hora='2026-11-23T10:00',mensajes=['2 kola 600, mejor 36 botellas'])
        plan=self.plan('2 kola 600','B01',cantidad=2)
        plan.operaciones.extend(self.plan('36 botellas de kola 600','B01','establecer',36,'suelta').operaciones)
        resultado=ejecutar_plan(solicitud,self.catalogo,plan,True)
        self.assertEqual(resultado['lineas'],[])
        self.assertIn('cantidad_no_convertible',resultado['motivos_revision'])
