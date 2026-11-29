"""Lectura de los archivos oficiales sin modificarlos."""

from datetime import date
from pathlib import Path
import os

import pandas as pd


class ClienteNoExiste(ValueError):
    pass


class ProductoNoExiste(ValueError):
    pass


class Catalogo:
    def __init__(self, raiz=None):
        self.raiz = Path(
            raiz if raiz is not None
            else os.environ.get("NOVADISTRIBUIDORA_INSUMOS", "insumos")
        )
        tablas = {}
        for nombre in (
            "productos", "clientes", "precios_escala",
            "sinonimos", "historial_pedidos",
        ):
            ruta = self.raiz / "datos" / f"{nombre}.parquet"
            if not ruta.is_file():
                raise FileNotFoundError(f"Falta el archivo requerido: {ruta}")
            tablas[nombre] = pd.read_parquet(ruta)

        for nombre, clave in (("productos", "sku"), ("clientes", "cliente_id")):
            tabla = tablas[nombre]
            if tabla[clave].isna().any() or tabla[clave].duplicated().any():
                raise ValueError(f"Identificadores inválidos en {nombre}.")

        self.productos = {
            fila["sku"]: fila
            for fila in tablas["productos"].to_dict("records")
        }
        self.clientes = {
            fila["cliente_id"]: fila
            for fila in tablas["clientes"].to_dict("records")
        }
        self.escalas = tablas["precios_escala"].to_dict("records")
        self.sinonimos = tablas["sinonimos"].to_dict("records")
        self.historial = tablas["historial_pedidos"].copy()
        self.historial["fecha_entrega"] = pd.to_datetime(
            self.historial["fecha_entrega"], errors="raise"
        )

        for producto in self.productos.values():
            if pd.isna(producto["sustituto_sku"]):
                producto["sustituto_sku"] = None
            sustituto = producto["sustituto_sku"]
            if sustituto and sustituto not in self.productos:
                raise ValueError(f"Sustituto fuera del catálogo: {sustituto}")

        if not set(self.sinonimos_skus()).issubset(self.productos):
            raise ValueError("Hay alias asociados a SKU inexistentes.")

        if not set(self.historial["sku"]).issubset(self.productos):
            raise ValueError("El historial contiene SKU inexistentes.")
        if not set(self.historial["cliente_id"]).issubset(self.clientes):
            raise ValueError("El historial contiene clientes inexistentes.")

    def sinonimos_skus(self):
        return [fila["sku"] for fila in self.sinonimos]

    def cliente(self, cliente_id):
        if cliente_id not in self.clientes:
            raise ClienteNoExiste(f"Cliente no encontrado: {cliente_id}")
        return dict(self.clientes[cliente_id])

    def producto(self, sku):
        if sku not in self.productos:
            raise ProductoNoExiste(f"Producto no encontrado: {sku}")
        return dict(self.productos[sku])

    def resolver_disponibilidad(self, sku, cantidad):
        """Devuelve producto entregable, sustitución y pendiente."""
        from app.reglas import entero_positivo

        entero_positivo(cantidad)
        solicitado = self.producto(sku)

        if solicitado["disponible"]:
            return solicitado, None, None

        sustituto = solicitado["sustituto_sku"]
        if sustituto:
            entregado = self.producto(sustituto)
            if entregado["disponible"]:
                return entregado, {
                    "sku_solicitado": sku,
                    "sku_entregado": sustituto,
                    "cantidad": cantidad,
                }, None

        return None, None, {
            "motivo": "agotado_sin_sustituto",
            "texto": solicitado["nombre"],
            "opciones": [sku],
        }

    def ultimo_pedido_entregado(self, cliente_id, fecha_recepcion):
        """Recupera un pedido entregado hasta la fecha de recepción."""
        self.cliente(cliente_id)
        limite = date.fromisoformat(fecha_recepcion)

        filas = self.historial.loc[
            (self.historial["cliente_id"] == cliente_id)
            & (self.historial["estado"] == "entregado")
            & (self.historial["fecha_entrega"].dt.date <= limite)
        ]

        if filas.empty:
            return []

        ultima_fecha = filas["fecha_entrega"].max()
        ultimos = filas.loc[filas["fecha_entrega"] == ultima_fecha]
        pedidos = ultimos["pedido_id"].unique()
        if len(pedidos) != 1:
            raise ValueError(
                "Hay varios pedidos entregados en la última fecha; "
                "el historial no permite determinar cuál fue el último."
            )

        return [
            {"sku": fila["sku"], "cantidad": int(fila["cantidad"])}
            for fila in ultimos.to_dict("records")
        ]
