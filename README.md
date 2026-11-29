# NovaDistribuidora — Laboratorio 3

Aplicación en desarrollo para convertir mensajes informales de pedidos
en resultados estructurados, aplicando las políticas oficiales.

## Preparación de los datos

Después de clonar el repositorio, crear la carpeta `insumos/` y colocar
los archivos publicados en GES con esta estructura:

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

Los archivos oficiales no se incluyen en Git ni en la imagen Docker.
La aplicación utilizará esta estructura mediante un montaje de solo lectura.

## Estado del proyecto

Se completó la inspección inicial de los cinco Parquet y de los
84 ejemplos de desarrollo.

La instalación de la aplicación, las pruebas y las evaluaciones se
documentarán al incorporar y verificar cada componente.
