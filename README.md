# NovaDistribuidora — Laboratorio 3

Aplicación que transforma mensajes informales de pedidos en resultados
estructurados mediante FastAPI, LangChain y OpenRouter. Python aplica
las reglas comerciales y MLflow registra las trazas.

## 1. Requisitos

- Git.
- Docker con Docker Compose.
- Cuenta y clave de OpenRouter.
- Archivos oficiales publicados en GES.

No se requiere instalar Python ni las dependencias de la aplicación
en la computadora anfitriona para ejecutar los contenedores y las pruebas.

## 2. Preparación

Clonar este repositorio e ingresar en su carpeta.

Crear `insumos/` y colocar los archivos oficiales con esta estructura:

    insumos/
      datos/
        clientes.parquet
        historial_pedidos.parquet
        precios_escala.parquet
        productos.parquet
        sinonimos.parquet
      ejemplos/
        mensajes_dev.jsonl
      politicas.md
      catalogo_problemas.md

Los insumos se montan en modo de solo lectura. No se incluyen en Git
ni se incorporan a la imagen Docker.

Copiar la configuración de ejemplo:

    cp .env.example .env

Editar `.env` e ingresar una clave propia en `OPENROUTER_API_KEY`.
La clave no debe publicarse ni compartirse en capturas.

La configuración actual utiliza:

- Modelo: `nvidia/nemotron-3.5-super-vl:free`.
- Máximo de salida: 8192 tokens.
- API: puerto 8000.
- MLflow: puerto 5002.

La disponibilidad y los límites del modelo gratuito dependen del proveedor.
Si cambia el modelo, deben repetirse las evaluaciones correspondientes.

Si un puerto está ocupado, modificar `API_PORT` o `MLFLOW_PORT` en `.env`.

## 3. Inicio

Desde la raíz del repositorio:

    docker compose config --quiet
    docker compose up -d --build
    docker compose ps

Abrir:

- API y documentación: http://127.0.0.1:8000/docs
- Salud: http://127.0.0.1:8000/health
- MLflow: http://127.0.0.1:5002

Ajustar las direcciones si se modificaron los puertos.

El primer inicio puede tardar por la descarga de imágenes y dependencias.

## 4. Interpretación de pedidos

Endpoint:

    POST /v1/pedidos/interpretar

Ejemplo desde una terminal:

    curl -sS http://127.0.0.1:8000/v1/pedidos/interpretar \
      -H 'Content-Type: application/json' \
      -d '{"cliente_id":"C001","fecha_hora":"2026-11-23T10:00","mensajes":["Mándeme 2 fardos de kola norte 600"]}'

Esta operación realiza una solicitud real a OpenRouter.

`fecha_hora` representa la recepción del último mensaje, en hora
de Guatemala, con formato `YYYY-MM-DDTHH:MM`.
Los cálculos utilizan esa fecha, no el reloj de ejecución.

La respuesta incluye cliente, estado, líneas, total, fecha de entrega,
sustituciones, pendientes, motivos de revisión y mensaje al cliente.

Estados comerciales:

- `confirmado`.
- `requiere_revision`.
- `fuera_de_alcance`.

Errores:

- HTTP 404: cliente inexistente.
- HTTP 422: solicitud inválida.
- HTTP 503: no se obtuvo una interpretación válida; el pedido no se confirma.

La aplicación interpreta solicitudes y no registra órdenes comerciales
ni modifica el historial oficial.

## 5. Pruebas automatizadas sin LLM

Las pruebas sustituyen las llamadas al modelo cuando corresponde.
No requieren una generación real de OpenRouter.

Ejecutar desde la raíz del repositorio:

    docker compose run --rm --no-deps \
      -e MLFLOW_TRACKING_URI= \
      -v "$PWD/tests:/app/tests:ro" \
      -v "$PWD/requirements-dev.txt:/app/requirements-dev.txt:ro" \
      api sh -c 'python -m pip install -q -r requirements-dev.txt &&
                 python -m unittest discover -s tests -v'

La ejecución verificada contiene 53 pruebas.

Se comprueban cálculos, catálogo, sustituciones, historial, correcciones,
exclusiones, repetición sin acumulación, validación de entrada,
contrato HTTP, salida estructurada y manejo de fallos de trazabilidad.

Una prueba con un plan simulado no demuestra que el LLM interprete
correctamente la frase original. Esa capacidad se evalúa por separado.

## 6. Evaluaciones con el modelo real

Los scripts de evaluación se ejecutan con Python 3 en la computadora
anfitriona. Usan la biblioteca estándar y requieren la API iniciada.

Muestra de ocho casos oficiales:

    python3 scripts/evaluar_pedidos.py \
      --salida evidencia/nueva_muestra.jsonl

Todos los casos oficiales:

    python3 scripts/evaluar_pedidos.py \
      --todos \
      --salida evidencia/nueva_evaluacion_oficial.jsonl

Casos propios:

    python3 scripts/evaluar_pedidos.py \
      --todos \
      --casos evaluacion/casos_propios.jsonl \
      --salida evidencia/nueva_evaluacion_propios.jsonl

Si la API usa otro puerto, añadir:

    --base-url http://127.0.0.1:PUERTO

Cada solicitud genera consumo de la cuota disponible en OpenRouter.
Los modelos gratuitos pueden aplicar límites diarios y por minuto.
No ejecutar evaluaciones simultáneas.

El evaluador conserva cada resultado y se detiene ante errores
de servicio. No sobrescribe un archivo existente.

Para continuar una evaluación con la misma configuración:

    python3 scripts/evaluar_pedidos.py \
      --todos \
      --continuar-desde evidencia/ARCHIVO_PREVIO.jsonl \
      --salida evidencia/NUEVA_CONTINUACION.jsonl

Se omiten los casos con HTTP 200, incluidos los incorrectos.
Los intentos previos se conservan. No se deben combinar resultados
de modelos o configuraciones diferentes como una única evaluación.

Para generar un resumen:

    python3 scripts/resumir_evaluacion.py evidencia/ARCHIVO.jsonl

Para ocho casos propios, añadir al resumen:

    --total-previsto 8

## 7. Criterio de evaluación

Se comparan estado, líneas, cantidades, precios, descuentos, subtotales,
total, fecha, sustituciones y motivos de revisión.

En pendientes se comparan motivo y opciones; el fragmento textual
no se compara literalmente.

El mensaje al cliente se comprueba como no vacío. Su coherencia
comercial requiere una revisión adicional.

Los errores de ejecución se reportan separados de las discrepancias
en respuestas HTTP 200. La latencia HTTP incluye el procesamiento
y el registro de trazabilidad.

## 8. MLflow y fallos

Experimento:

    NovaDistribuidora - pedidos

En la pestaña Traces se registran entrada, plan, respuesta, modelo,
versión del prompt, tokens y duración de procesamiento.

MLflow utiliza un volumen persistente para su base y artefactos.
La API puede devolver pedidos aunque MLflow no esté disponible.

La prueba documentada detuvo realmente el contenedor de MLflow,
utilizó el motor y catálogo reales y simuló únicamente el LLM.
La salud fue degradada y el pedido respondió HTTP 200.
Después se verificó la recuperación de MLflow.

El script correspondiente es:

    scripts/probar_caida_mlflow.py

Debe ejecutarse mediante el procedimiento de contenedor de prueba;
necesita HTTPX y MLflow detenido. No utiliza el modelo real.

Las trazas de pedidos exitosos y de un error simulado fueron guardadas
y recuperadas. Los errores del intérprete se registran desde la actualización
correspondiente; no se reconstruyen retroactivamente los fallos históricos.

## 9. Resultados y limitaciones actuales

- 53 pruebas automatizadas verificadas.
- Pedido oficial D079 comprobado por HTTP y recuperado desde MLflow.
- Ocho casos propios preparados, pendientes de evaluación con el LLM.
- Evaluación parcial del prompt v2:
  - 32 intentos.
  - 31 respuestas HTTP 200.
  - 30 coincidencias.
  - D028: presentación elegida sin aclaración del cliente.
  - D032: ejecución interrumpida por HTTP 429 del proveedor.
- La continuación inicial también recibió un límite del proveedor.

Estos resultados no constituyen una evaluación completa de los 84 casos.

Siguen pendientes la evaluación restante, los casos propios, la
comparación de alternativas por calidad, latencia y costo y la revisión
del mensaje al cliente.

## 10. Detener y retomar

Detener conservando contenedores y volúmenes:

    docker compose stop

Retomar:

    docker compose up -d

Evitar `docker compose down -v` si se desea conservar los registros
locales de MLflow.

## 11. Documentación adicional

- `DECISIONES.md`: arquitectura, alternativas, políticas y limitaciones.
- `AGENTS.md`: instrucciones de desarrollo.
- `tests/`: pruebas automatizadas.
- `evaluacion/casos_propios.jsonl`: casos propios con referencia.
- `evidencia/`: resultados y comprobaciones.

## 12. Verificación desde un clon limpio

Se verificó una copia obtenida mediante Git, con insumos oficiales
colocados por separado, puertos y volúmenes independientes.

Las 53 pruebas automatizadas pasaron. La API arrancó, respondió a la
comprobación de salud y publicó el endpoint de interpretación.

Se utilizó una clave ficticia: esta comprobación no evaluó autenticación
ni generación real de OpenRouter. La conexión real se verificó por separado.

Evidencias:
- evidencia/pruebas_clon_limpio.txt
- evidencia/arranque_clon_limpio.txt
- evidencia/commit_clon_verificado.txt

## 13. Actualización consolidada y comparación sin consumir cuota

Ejecutar desde la raíz:

    bash scripts/cierre_sin_llm.sh

El procedimiento ejecuta las pruebas actualizadas (66 métodos; uno incluye
los ocho casos propios con planes controlados), recrea los servicios y
compara dos arquitecturas reutilizando planes reales ya guardados en MLflow.
No llama a OpenRouter. La comparación depende de conservar el volumen MLflow
que contiene las trazas históricas; un clon nuevo no tendrá esas trazas.

Los datos recuperados se guardan en:

    evidencia/planes_recuperados_v2.jsonl

Los resultados se guardan en:

    evidencia/comparacion_arquitecturas.json
    evidencia/comparacion_arquitecturas.jsonl

La comparación también crea runs en el experimento
`NovaDistribuidora - comparación de arquitecturas`.

Para reproducir la comparación desde el caché publicado, sin necesitar
el servidor original ni consultar el LLM:

    docker compose run --rm --no-deps \
      -v "$PWD/evidencia:/app/evidencia" \
      api python -m scripts.comparar_trazas --solo-cache

Si no existen planes recuperados, el script se detiene y no inventa
resultados. La comparación mide calidad de campos y latencia Python sobre
los mismos planes. La inferencia y los tokens originales son compartidos;
no se contabilizan como dos nuevas generaciones. Las limitaciones se
explican en DECISIONES.md.

La variante por defecto es `verificada`: revisa ciertas menciones genéricas
contra nombres y alias del catálogo antes de confirmar una presentación.
Para continuar la evaluación histórica del prompt v2 sin esta verificación,
configurar `LLM_VARIANTE=base` en .env y recrear la API antes de continuar.

Los resultados históricos de las secciones anteriores siguen siendo
parciales. Las pruebas actualizadas no completan la evaluación pendiente
del LLM ni sustituyen la validación con casos nuevos.

### Entrega y reproducibilidad
El repositorio es público e incluye el código, las pruebas automatizadas, los casos propios, las capturas de MLflow y los resultados de la comparación. Los planes recuperados permiten reproducir el análisis sin acceder al volumen original de MLflow. La versión entregada se identifica mediante la etiqueta entrega-lab3. Las credenciales y los insumos oficiales se configuran por separado siguiendo las instrucciones anteriores.
- Incluir el caché de planes y los resultados para que pueda reproducirse
  el replay sin el volumen MLflow de la computadora original.
