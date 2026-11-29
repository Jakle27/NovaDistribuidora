"""Registro de trazas sin convertir MLflow en una dependencia obligatoria."""

import logging
import os
from urllib.request import urlopen

logger = logging.getLogger(__name__)


def mlflow_disponible():
    uri = os.environ.get("MLFLOW_TRACKING_URI")
    if not uri:
        return False
    try:
        with urlopen(f"{uri.rstrip('/')}/health", timeout=1) as respuesta:
            return respuesta.status == 200
    except (OSError, ValueError):
        return False


def registrar_traza(entrada, plan, salida, tokens, inicio_ms, duracion_ms):
    if not os.environ.get("MLFLOW_TRACKING_URI"):
        return False

    try:
        if not mlflow_disponible():
            return False

        # Limitar las esperas de la biblioteca de tracking.
        os.environ.setdefault("MLFLOW_HTTP_REQUEST_TIMEOUT", "2")
        os.environ.setdefault("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "0")

        import mlflow

        mlflow.set_tracking_uri(os.environ["MLFLOW_TRACKING_URI"])
        mlflow.set_experiment("NovaDistribuidora - pedidos")

        mlflow.log_trace(
            name="interpretar_pedido",
            request=entrada,
            response=salida,
            attributes={
                "plan": plan,
                "modelo": os.environ.get("OPENROUTER_MODEL", ""),
                "version_prompt": "v2",
                "tokens": tokens,
                "latencia_procesamiento_ms": duracion_ms,
            },
            tags={"aplicacion": "NovaDistribuidora"},
            start_time_ms=inicio_ms,
            execution_time_ms=duracion_ms,
        )
        return True
    except Exception:
        # No imprimir credenciales ni detalles de solicitudes externas.
        logger.warning("No se pudo registrar la traza en MLflow.")
        return False
