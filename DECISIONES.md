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
