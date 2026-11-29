# Decisiones de diseño

## Arquitectura adoptada

Se separa la interpretación del lenguaje de los cálculos comerciales.
El LLM identificará la intención, los productos candidatos y las
operaciones solicitadas. Python validará los identificadores y aplicará
cantidades, disponibilidad, precios, descuentos, crédito y fechas.

Se consideró delegar el pedido completo al LLM. Se descarta esa opción
porque los cálculos y las condiciones comerciales deben verificarse
contra los archivos oficiales.

## Políticas por tipo de problema

| Código | Problema | Política | Verificación |
|---|---|---|---|
| P01 | Alias y errores ortográficos | Interpretar contra el catálogo; conservar ambigüedades | Pendiente: evaluación del LLM y casos propios |
| P02 | Unidades y docenas | Convertir solo a empaques completos, sin redondear | test_reglas y test_pedidos |
| P03 | Cantidad omitida | Interpretar una unidad de venta | Pendiente: evaluación del LLM |
| P04 | Pedido habitual | Recuperar el último entregado; aplicar agregados y exclusiones | test_catalogo y test_operaciones |
| P05 | Correcciones | Reemplazar la cantidad del producto identificado | test_operaciones |
| P06 | Varios mensajes | Aplicar las operaciones en el orden recibido | Motor probado; interpretación pendiente |
| P07 | Producto ambiguo | Registrar pendiente con opciones; no elegir automáticamente | test_pedidos |
| P08 | Agotado | Sustituir si existe sustituto disponible; si no, revisión | test_catalogo y test_pedidos |
| P09 | Producto inexistente | Registrar pendiente; no inventar SKU | Catálogo rechaza SKU; interpretación pendiente |
| P10 | Crédito insuficiente | Conservar líneas y marcar credito_excedido | test_reglas y test_pedidos |
| P11 | Hora de corte | A las 14:00 o después, desplazar recepción y buscar visita posterior | test_reglas |
| P12 | Mensaje sin pedido | Sin líneas, total cero y fecha nula | Motor probado; interpretación pendiente |
| P13 | Audio transcrito | Procesar el texto sin suponer acceso al audio original | Pendiente: evaluación del LLM |

## Alternativas del motor

- Cantidades inexactas: se descarta redondear porque modifica lo solicitado.
- Ambigüedad: se descarta elegir el producto más barato o disponible.
- Correcciones: se usa reemplazo explícito; las menciones adicionales se suman.
- Importes: se usa Decimal y redondeo de mitad hacia arriba.
- Sustituciones: se mantiene la cantidad de unidades de venta y se usa
  el precio del producto entregado.

## Repetición de solicitudes

El motor interpreta y calcula sin registrar pedidos comerciales ni
modificar los archivos oficiales. Una ejecución no debe acumular las
cantidades de otra. Esta propiedad se verifica mediante pruebas.
No se presupone que un LLM produzca siempre el mismo texto.

## Verificaciones pendientes para la entrega

- Validación del contrato FastAPI y solicitudes inválidas.
- Validación de la salida estructurada del LLM.
- Interpretación de los 84 casos oficiales y casos propios.
- Intentos de modificar precios, descuentos e instrucciones.
- Disponibilidad de la API durante una interrupción de MLflow.
- Comparación de dos alternativas: calidad, latencia y costo.
- Instalación y ejecución desde un clon limpio.

Los resultados pendientes no se consideran comprobados.

## Evaluación parcial del prompt v2

La ejecución registrada procesó 32 intentos: 30 coincidencias con la
referencia, una discrepancia de interpretación en D028 y un error de
servicio en D032. No constituye una evaluación completa de los 84 casos.

En D028 se eligió una presentación de Naranjita que el cliente no indicó.
La política exige conservar B04 y B05 como opciones y solicitar revisión.
La prueba del motor verifica el tratamiento de esa ambigüedad cuando
el intérprete entrega ambos candidatos. No demuestra que el LLM siempre
los identifique correctamente.

En D032 el proveedor respondió HTTP 429. La API devolvió HTTP 503 sin
confirmar el pedido. El intento se conserva como fallo de disponibilidad.
No se realizan reintentos automáticos ilimitados ni se sustituyen
resultados incorrectos por nuevos intentos.

La continuación de esta evaluación debe mantener el mismo modelo,
prompt v2 y límite de 8192 tokens. Los resultados se guardarán en otro
archivo. Los casos con HTTP 200 no se repetirán para reemplazar su
resultado original.

## Alcance de la validación estructural

Las pruebas rechazan cantidades inválidas, campos comerciales ajenos
al esquema, acciones no permitidas y SKU inexistentes. Estas barreras
no garantizan que el LLM reconozca todos los candidatos posibles.
Esa capacidad se mide mediante evaluaciones con mensajes reales
de desarrollo y casos propios.

## Interrupción real de MLflow

Se detuvo el contenedor de MLflow y se verificó la API mediante TestClient
en un contenedor de prueba. Se utilizaron el catálogo y el motor reales;
solo la interpretación del LLM fue simulada.

Durante la interrupción, /health respondió HTTP 200 con estado degradado.
El pedido respondió HTTP 200, estado confirmado y total Q240.00.
Después se inició MLflow y se comprobó su recuperación con HTTP 200.

Evidencias:
- evidencia/interrupcion_real_mlflow.txt
- evidencia/recuperacion_mlflow.txt

Esta prueba no realizó solicitudes a OpenRouter.

## Actualización consolidada: dos arquitecturas sin nuevas generaciones

Se conserva el intérprete con prompt v2 y se comparan dos arquitecturas:

| Alternativa | Tratamiento del plan LLM | Ventaja | Limitación |
|---|---|---|---|
| base | Utiliza los candidatos propuestos por el LLM | Menor trabajo Python | Puede confirmar una presentación omitida, como D028 |
| verificada | Expande menciones genéricas mediante nombres y alias del catálogo | Puede detectar candidatos omitidos; no usa disponibilidad para elegir | La verificación es conservadora y no resuelve todo el lenguaje informal |

La variante entregada por defecto es `verificada`. Puede seleccionarse
`LLM_VARIANTE=base` en .env y recrear la API para reproducir el comportamiento
anterior. No deben mezclarse ambas configuraciones en una evaluación.

La comparación propuesta reutiliza planes reales recuperados de trazas
MLflow y verifica primero que la arquitectura base reproduzca el resultado
HTTP original. Ambas variantes procesan exactamente el mismo plan. Se mide
la calidad estructurada y el tiempo del procesamiento Python. Se conservan
la latencia HTTP y los tokens originales como contexto compartido.

El costo adicional de generación del replay es USD 0 porque no se hacen
llamadas al LLM. Esto no significa que una nueva inferencia siempre tenga
costo cero. La latencia Python del replay no equivale a la latencia completa
con el proveedor. Los casos sin trazas recuperables se excluyen y se reporta
la cobertura, sin completar ni inventar registros.

Los resultados se guardan en evidencia/comparacion_arquitecturas.json y
.jsonl y se registran como dos runs en MLflow, si el servidor está disponible.
La selección final debe revisarse a partir de esos resultados, sin afirmar
que corrige todos los casos ocultos. D028 original permanece en la evidencia.

## Correcciones adicionales y validación

Una corrección explícita a una cantidad no convertible ya no conserva
silenciosamente la cantidad anterior. Se deriva a revisión.

Se valida también el esquema de respuesta de la API, incluyendo coherencia
entre total, subtotales y estado. El mensaje comercial se genera mediante
plantillas deterministas basadas en los importes calculados. Esta decisión
reduce promesas e importes inventados; el LLM interpreta el lenguaje.

Se corrigió la referencia de P004: C001 visita lunes y jueves. Un miércoles
a las 14:00 pasa a recibirse el jueves y la primera visita posterior es el
lunes 30 de noviembre de 2026, no el jueves siguiente. La referencia anterior
se había escrito manualmente y se detectó al probar los ocho casos propios
con planes controlados. Estas pruebas no equivalen a evaluar el LLM sobre
los ocho mensajes.

Las dependencias OpenTelemetry están fijadas por compatibilidad con MLflow
2.22.0. La persistencia de trazas exitosas y fallidas ya se comprobó en el
entorno del proyecto. Los fallos históricos no se vuelven a etiquetar como
éxitos ni se recrean como si fueran trazas originales.

## Selección después del replay corregido

Se selecciona la arquitectura verificada: obtuvo 31 coincidencias en
31 planes reales recuperados. La base obtuvo 30 en los mismos 31 planes.

La corrección de la presentación quintal eliminó la regresión D013.
Se conserva la comparación anterior para documentar ese hallazgo.
El replay no realizó nuevas generaciones y su costo adicional de LLM
fue USD 0. La latencia Python se reporta separada de la latencia HTTP
original compartida.

La selección se apoya en casos de desarrollo conocidos. No demuestra
exactitud del 100% en mensajes nuevos ni completa los 84 casos oficiales.
