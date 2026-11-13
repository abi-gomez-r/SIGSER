"""Genera un respaldo de la base de datos en /respaldos.
Uso: python scripts/respaldar_bd.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import Config  # noqa: E402
from app.datos.respaldo import respaldar  # noqa: E402


def main():
    try:
        ruta = respaldar(Config.DB_CONFIG)
    except RuntimeError as e:
        sys.exit(f"ERROR: {e}")
    print(f"Respaldo creado: {ruta}")


if __name__ == "__main__":
    main()
