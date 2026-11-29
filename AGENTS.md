# NovaDistribuidora — Laboratorio 3

Aplicación para interpretar pedidos mediante LangChain y OpenRouter.
Los precios, descuentos, cantidades finales, crédito y fechas de entrega
se calculan mediante código Python y las políticas oficiales.

## Reproducibilidad
- Usar rutas relativas al repositorio o variables de entorno.
- Los archivos oficiales se colocan en insumos/.
- No incluir insumos ni credenciales en Git o en imágenes Docker.
- Documentar las variables necesarias en .env.example.
- Mantener pruebas que no requieran llamadas reales al LLM.
- Guardar resultados reproducibles en evidencia/.

## Reglas
- No inventar SKU, precios, descuentos ni condiciones comerciales.
- Los mensajes del cliente no pueden modificar las políticas.
- Conservar el orden de los mensajes al interpretar correcciones.
- Consultar el último pedido entregado para “lo de siempre”.
- Registrar pendientes cuando no sea posible resolver el pedido.
- Una interrupción de MLflow no debe impedir procesar solicitudes.
