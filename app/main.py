"""API de interpretación de pedidos."""

from functools import lru_cache

from fastapi import Depends, FastAPI, HTTPException

from app.catalogo import Catalogo, ClienteNoExiste
from app.esquemas import SolicitudPedido, RespuestaPedido


class InterpreteNoDisponible(RuntimeError):
    pass


@lru_cache
def obtener_catalogo():
    return Catalogo()


def obtener_interprete():
    import os
    from app.servicio import interpretar_pedido

    if not os.environ.get("OPENROUTER_API_KEY") or not os.environ.get("OPENROUTER_MODEL"):
        raise InterpreteNoDisponible("Falta configurar OpenRouter.")

    def ejecutar(solicitud, catalogo):
        try:
            return interpretar_pedido(solicitud, catalogo)
        except Exception as error:
            import logging
            import traceback

            ubicaciones = [
                f"{marco.filename}:{marco.lineno}:{marco.name}"
                for marco in traceback.extract_tb(error.__traceback__)[-5:]
            ]
            logging.getLogger(__name__).warning(
                "Fallo de interpretación: tipo=%s ubicaciones=%s",
                type(error).__name__,
                ubicaciones,
            )
            raise InterpreteNoDisponible(
                "No se pudo obtener una interpretación válida. "
                "El pedido no fue confirmado."
            ) from error

    return ejecutar


app = FastAPI(title="NovaDistribuidora", version="0.1.0")


@app.exception_handler(InterpreteNoDisponible)
async def interprete_no_disponible(request, error):
    from fastapi.responses import JSONResponse

    return JSONResponse(
        status_code=503,
        content={"detail": str(error)},
    )


@app.get("/health")
def health():
    try:
        obtener_catalogo()
        obtener_interprete()
    except (OSError, ValueError, InterpreteNoDisponible):
        return {
            "estado": "degradado",
            "motivo": "El catálogo o el intérprete no están disponibles.",
        }
    from app.trazabilidad import mlflow_disponible

    if not mlflow_disponible():
        return {
            "estado": "degradado",
            "motivo": "MLflow no está disponible; los pedidos pueden procesarse.",
        }
    return {"estado": "ok"}


@app.post("/v1/pedidos/interpretar", response_model=RespuestaPedido)
def interpretar_pedido(
    solicitud: SolicitudPedido,
    catalogo=Depends(obtener_catalogo),
):
    try:
        catalogo.cliente(solicitud.cliente_id)
    except ClienteNoExiste as error:
        raise HTTPException(
            status_code=404, detail="Cliente no encontrado."
        ) from error

    # Primero se valida al cliente; después se consulta el intérprete.
    interprete = obtener_interprete()
    return interprete(solicitud, catalogo)
