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
