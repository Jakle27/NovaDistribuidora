"""Comparación pareada de arquitecturas sobre planes LLM reales ya registrados.
No invoca OpenRouter. No estima calidad sobre casos sin trazas recuperadas.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path
from statistics import mean

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.catalogo import Catalogo
from app.esquemas import SolicitudPedido
from app.interpretacion import PlanPedido
from app.servicio import ejecutar_plan
from app.evaluacion import diferencias


def leer(ruta):
    with Path(ruta).open(encoding='utf-8-sig') as f:
        return [json.loads(l) for l in f if l.strip()]


def decodificar(valor):
    if isinstance(valor,str):
        try:
            return json.loads(valor)
        except ValueError:
            pass
    return valor


def clave(entrada):
    return json.dumps(entrada,ensure_ascii=False,sort_keys=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--resultados',default='evidencia/evaluacion_completa_prompt_v2.jsonl')
    p.add_argument('--salida',default='evidencia/comparacion_arquitecturas')
    p.add_argument('--cache',default='evidencia/planes_recuperados_v2.jsonl')
    p.add_argument('--solo-cache',action='store_true')
    args=p.parse_args()
    base=Path(__file__).resolve().parents[1]
    resultados=leer(base/args.resultados)
    catalogo=Catalogo()
    casos={c['id']:c for c in leer(catalogo.raiz/'ejemplos/mensajes_dev.jsonl')}
    elegibles={r['id']:r for r in resultados if r.get('http')==200}
    entradas={clave(casos[i]['entrada']):i for i in elegibles}
    cache=base/args.cache
    recuperados={r['id']:r for r in leer(cache)} if cache.exists() else {}
    if not args.solo_cache:
        os.environ.setdefault('MLFLOW_HTTP_REQUEST_TIMEOUT','3')
        os.environ.setdefault('MLFLOW_HTTP_REQUEST_MAX_RETRIES','0')
        from mlflow import MlflowClient
        cliente=MlflowClient()
        exp=cliente.get_experiment_by_name('NovaDistribuidora - pedidos')
        if exp is None:
            raise SystemExit('No existe el experimento de pedidos.')
        cache.parent.mkdir(parents=True,exist_ok=True)
        token=None
        with cache.open('a',encoding='utf-8') as f:
            for pagina in range(10):
                refs=cliente.search_traces([exp.experiment_id],max_results=20,page_token=token,include_spans=False)
                print(f'Página {pagina+1}: {len(refs)} referencias; planes recuperados {len(recuperados)}',flush=True)
                for ref in refs:
                    if str(ref.info.status).split('.')[-1] != 'OK':
                        continue
                    try:
                        traza=cliente.get_trace(ref.info.request_id)
                        for span in traza.data.spans:
                            entrada=decodificar(span.inputs)
                            identificador=entradas.get(clave(entrada))
                            if not identificador or identificador in recuperados:
                                continue
                            observado=decodificar(span.outputs)
                            if observado != elegibles[identificador]['obtenido']:
                                continue
                            attrs=span.attributes
                            plan=decodificar(attrs.get('plan'))
                            if not isinstance(plan,dict):
                                continue
                            plan=PlanPedido.model_validate(plan)
                            candidato=ejecutar_plan(SolicitudPedido.model_validate(entrada),catalogo,plan,False)
                            # No aceptar como base una reconstrucción diferente del original.
                            if diferencias(elegibles[identificador]['obtenido'],candidato):
                                continue
                            dato={'id':identificador,'trace_id':ref.info.request_id,'entrada':entrada,'plan':plan.model_dump(),'tokens':decodificar(attrs.get('tokens',{})),'modelo':decodificar(attrs.get('modelo',''))}
                            recuperados[identificador]=dato
                            f.write(json.dumps(dato,ensure_ascii=False)+'\n');f.flush()
                            print('Recuperado:',identificador,flush=True)
                    except Exception as e:
                        print('Referencia omitida:',type(e).__name__,flush=True)
                token=getattr(refs,'token',None)
                if not token or set(elegibles).issubset(recuperados):
                    break
    filas=[]
    for identificador,dato in recuperados.items():
        if identificador not in elegibles:
            continue
        solicitud=SolicitudPedido.model_validate(dato['entrada'])
        plan=PlanPedido.model_validate(dato['plan'])
        for nombre,guardia in [('base',False),('verificada',True)]:
            tiempos=[]
            for _ in range(10):
                inicio=time.perf_counter();salida=ejecutar_plan(solicitud,catalogo,plan,guardia)
                tiempos.append(time.perf_counter()-inicio)
            fallos=diferencias(casos[identificador]['esperado'],salida)
            filas.append({'id':identificador,'variante':nombre,'trace_id':dato['trace_id'],'correcto':not fallos,'campos_diferentes':fallos,'latencia_python_media_s':mean(tiempos),'latencia_http_original_s':elegibles[identificador]['latencia_s'],'tokens_generacion_original':dato['tokens'],'modelo':dato['modelo'],'costo_llm_adicional_usd':0,'obtenido':salida})
    if not filas:
        raise SystemExit('No se recuperaron planes utilizables. No se generó una comparación ficticia.')
    destino=base/args.salida;destino.parent.mkdir(parents=True,exist_ok=True)
    resumen={'metodo':'Replay pareado de planes LLM reales; misma interpretación para ambas arquitecturas. No son nuevas generaciones ni una evaluación independiente de los 84 casos.','casos_pareados':len(filas)//2,'http_200_en_archivo_origen':len(elegibles),'llamadas_nuevas_openrouter':0,'costo_adicional_llm_usd':0,'variantes':{}}
    for variante in ['base','verificada']:
        parte=[r for r in filas if r['variante']==variante]
        resumen['variantes'][variante]={'correctos':sum(r['correcto'] for r in parte),'total':len(parte),'coincidencia_pct':round(100*sum(r['correcto'] for r in parte)/len(parte),2),'latencia_python_media_ms':round(mean(r['latencia_python_media_s'] for r in parte)*1000,4),'latencia_http_original_media_s':round(mean(r['latencia_http_original_s'] for r in parte),3),'costo_llm_adicional_usd':0,'fallos':[r['id'] for r in parte if not r['correcto']]}
    resumen['nota_costo']='El replay no genera tokens. El costo original y los tokens son compartidos, no se suman como dos consumos. Los tokens recuperados se conservan por caso; no se inventan valores ausentes.'
    destino.with_suffix('.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in filas),encoding='utf-8')
    destino.with_suffix('.json').write_text(json.dumps(resumen,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(resumen,ensure_ascii=False,indent=2))
    if not args.solo_cache:
        try:
            from mlflow import MlflowClient
            c=MlflowClient();nombre='NovaDistribuidora - comparación de arquitecturas'
            exp=c.get_experiment_by_name(nombre)
            eid=exp.experiment_id if exp else c.create_experiment(nombre)
            for variante,metricas in resumen['variantes'].items():
                run=c.create_run(eid,tags={'mlflow.runName':variante,'metodo':'replay_pareado','generacion_nueva':'false'})
                rid=run.info.run_id
                c.log_param(rid,'variante',variante);c.log_param(rid,'casos_pareados',resumen['casos_pareados'])
                for k in ['coincidencia_pct','latencia_python_media_ms','costo_llm_adicional_usd']:
                    c.log_metric(rid,k,float(metricas[k]))
                c.log_artifact(rid,str(destino.with_suffix('.json')))
                c.log_artifact(rid,str(destino.with_suffix('.jsonl')))
                c.set_terminated(rid)
            print('Comparación registrada en MLflow.',flush=True)
        except Exception as e:
            print('Resultados locales guardados; fallo de registro MLflow:',type(e).__name__,flush=True)

if __name__=='__main__':
    main()
