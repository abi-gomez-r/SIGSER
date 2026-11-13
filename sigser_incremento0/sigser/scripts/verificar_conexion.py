"""Comprueba que SIGSER puede conectarse a MySQL con los datos de .env.
Uso: python scripts/verificar_conexion.py
"""
import sys
from pathlib import Path

import mysql.connector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import Config  # noqa: E402


def main():
    cfg = Config.DB_CONFIG
    print(f"Conectando a {cfg['host']}:{cfg['port']} base '{cfg['database']}' como '{cfg['user']}'...")
    try:
        db = mysql.connector.connect(**cfg)
    except mysql.connector.Error as e:  # el mensaje de MySQL no incluye la contraseña
        sys.exit(f"ERROR de conexión: {e}")
    cur = db.cursor()
    cur.execute("SELECT VERSION()")
    print("Versión del servidor:", cur.fetchone()[0])
    cur.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = %s",
                (cfg["database"],))
    print("Tablas y vistas en la base:", cur.fetchone()[0])
    cur.close()
    db.close()
    print("Conexión correcta.")


if __name__ == "__main__":
    main()
