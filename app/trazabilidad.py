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
                "arquitectura": os.environ.get("LLM_VARIANTE", "verificada"),
                "max_tokens": int(os.environ.get("LLM_MAX_TOKENS", "8192")),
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


def registrar_fallo(entrada, tipo_error, inicio_ms, duracion_ms, plan=None):
    """Registra un intento fallido sin propagar errores de tracking."""
    if not os.environ.get("MLFLOW_TRACKING_URI"):
        return False

    try:
        if not mlflow_disponible():
            return False

        os.environ.setdefault("MLFLOW_HTTP_REQUEST_TIMEOUT", "2")
        os.environ.setdefault("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "0")

        import mlflow
        from mlflow import MlflowClient

        mlflow.set_tracking_uri(os.environ["MLFLOW_TRACKING_URI"])
        experimento = mlflow.set_experiment("NovaDistribuidora - pedidos")
        cliente = MlflowClient()

        span = cliente.start_trace(
            name="interpretar_pedido_fallido",
            experiment_id=experimento.experiment_id,
            inputs=entrada,
            attributes={
                "tipo_error": tipo_error,
                "modelo": os.environ.get("OPENROUTER_MODEL", ""),
                "version_prompt": "v2",
                "arquitectura": os.environ.get("LLM_VARIANTE", "verificada"),
                "max_tokens": int(os.environ.get("LLM_MAX_TOKENS", "8192")),
                "plan": plan,
            },
            tags={"aplicacion": "NovaDistribuidora", "resultado": "fallido"},
            start_time_ns=inicio_ms * 1_000_000,
        )
        cliente.end_trace(
            request_id=span.request_id,
            outputs={
                "error": tipo_error,
                "pedido_confirmado": False,
            },
            status="ERROR",
            end_time_ns=(inicio_ms + max(1, duracion_ms)) * 1_000_000,
        )
        return span.request_id
    except Exception:
        logger.warning("No se pudo registrar el fallo en MLflow.")
        return False
