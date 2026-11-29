"""API de interpretación de pedidos."""

from functools import lru_cache

from fastapi import Depends, FastAPI, HTTPException

from app.catalogo import Catalogo, ClienteNoExiste
from app.esquemas import SolicitudPedido


class InterpreteNoDisponible(RuntimeError):
    pass


@lru_cache
def obtener_catalogo():
    return Catalogo()


def obtener_interprete():
    # Se reemplazará por la integración real con LangChain y OpenRouter.
    raise InterpreteNoDisponible("El intérprete aún no está configurado.")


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
    return {"estado": "ok"}


@app.post("/v1/pedidos/interpretar")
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
