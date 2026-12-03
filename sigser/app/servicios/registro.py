"""Bitácora de eventos y errores (archivo logs/sigser.log, con rotación).

Reglas: NUNCA registrar contraseñas, hashes ni el texto que el usuario escribió como identificador.
"""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import has_request_context, request, session

RAIZ = Path(__file__).resolve().parent.parent.parent
_log = logging.getLogger("sigser")


def configurar_registro(app):
    """Crea la carpeta y el archivo de bitácora (una sola vez por archivo)."""
    carpeta = Path(app.config["LOG_DIR"])
    if not carpeta.is_absolute():
        carpeta = RAIZ / carpeta
    carpeta.mkdir(parents=True, exist_ok=True)
    archivo = str(carpeta / "sigser.log")
    for h in _log.handlers:
        if getattr(h, "baseFilename", None) == archivo:
            return
    handler = RotatingFileHandler(archivo, maxBytes=1_000_000, backupCount=5, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    _log.setLevel(logging.INFO)
    _log.addHandler(handler)
    app.logger.addHandler(handler)  # también los errores no controlados de Flask


def _limpio(valor):
    """Evita que un texto con saltos de línea falsifique entradas de la bitácora."""
    return str(valor).replace("\r", " ").replace("\n", " ")


def registrar_evento(evento, /, **detalle):
    """Ejemplo: registrar_evento('estudiante_creado', id_estudiante=5)."""
    if has_request_context():
        quien = f"usuario={session.get('id_usuario', '-')} rol={session.get('rol', '-')} ip={request.remote_addr}"
    else:
        quien = "usuario=- rol=- ip=-"
    extra = " ".join(f"{k}={_limpio(v)}" for k, v in detalle.items())
    _log.info("%s | %s | %s", evento, quien, extra)


def registrar_error(contexto, excepcion):
    """Guarda un error controlado (por ejemplo, de MySQL) con su detalle técnico."""
    _log.error("%s | %s: %s", contexto, type(excepcion).__name__, _limpio(excepcion))
