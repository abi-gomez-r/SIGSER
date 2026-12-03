"""Configuración de SIGSER. Todos los valores sensibles vienen del archivo .env (nunca de Git)."""
import os

from dotenv import load_dotenv

load_dotenv()


def _activo(nombre):
    """Lee una variable de entorno tipo interruptor: '1' o 'true' = activo."""
    return os.getenv(nombre, "0").strip().lower() in ("1", "true", "si", "sí")


class Config:
    # Si falta SECRET_KEY o DB_USER la app no arranca (mejor fallar que correr mal configurada)
    SECRET_KEY = os.environ["SECRET_KEY"]
    DB_CONFIG = {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.environ["DB_USER"],
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "sigser"),
    }
    # El modo debug muestra errores detallados: SOLO en desarrollo (FLASK_DEBUG=1)
    DEBUG = _activo("FLASK_DEBUG")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # Poner SESSION_COOKIE_SECURE=1 cuando el sistema se sirva por HTTPS
    SESSION_COOKIE_SECURE = _activo("SESSION_COOKIE_SECURE")
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 2  # 2 horas
    # Límite de intentos de acceso (valores provisionales, ajustables por variable de entorno)
    LOGIN_MAX_INTENTOS = int(os.getenv("LOGIN_MAX_INTENTOS", "5"))
    LOGIN_MINUTOS_BLOQUEO = int(os.getenv("LOGIN_MINUTOS_BLOQUEO", "15"))
    # Reportes de avance en PDF (límite provisional por archivo)
    REPORTE_MAX_MB = int(os.getenv("REPORTE_MAX_MB", "5"))
    MAX_CONTENT_LENGTH = (REPORTE_MAX_MB + 1) * 1024 * 1024  # Flask corta cuerpos más grandes
    # Carpeta PRIVADA de documentos (fuera de static; relativa a la raíz si no es absoluta)
    ALMACENAMIENTO_DIR = os.getenv("ALMACENAMIENTO_DIR", "almacenamiento")
    # Carpeta de bitácora (relativa a la raíz del proyecto si no es absoluta)
    LOG_DIR = os.getenv("LOG_DIR", "logs")
