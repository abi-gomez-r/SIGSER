"""Aplica las migraciones pendientes de /migraciones.

Uso:
  python scripts/migrar.py            -> solo muestra qué se aplicaría (no cambia nada)
  python scripts/migrar.py --aplicar  -> genera un respaldo y luego aplica las pendientes
"""
import sys
from pathlib import Path

import mysql.connector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import Config  # noqa: E402
from app.datos import migraciones  # noqa: E402
from app.datos.respaldo import respaldar  # noqa: E402


def main():
    aplicar = "--aplicar" in sys.argv[1:]
    try:
        db = mysql.connector.connect(**Config.DB_CONFIG)
    except mysql.connector.Error as e:
        sys.exit(f"ERROR de conexión: {e}")

    # Solo consulta (y crea la tabla de control si no existe)
    faltan = migraciones.pendientes(db)
    if not faltan:
        print("Base de datos al día: no hay migraciones pendientes.")
        return
    print("Migraciones pendientes:")
    for p in faltan:
        print("  -", p.name)
    if not aplicar:
        print("\nNo se cambió nada. Para aplicarlas: python scripts/migrar.py --aplicar")
        return

    # Respaldo OBLIGATORIO antes de modificar la base
    try:
        ruta = respaldar(Config.DB_CONFIG, etiqueta="antes_de_migrar")
    except RuntimeError as e:
        sys.exit(f"ERROR: no se aplicó nada porque falló el respaldo previo. {e}")
    print(f"\nRespaldo previo: {ruta}")

    for p in faltan:
        try:
            migraciones.aplicar(db, p)
        except mysql.connector.Error as e:
            sys.exit(f"ERROR en {p.name}: {e}\nRestaura el respaldo indicado arriba antes de reintentar.")
        print("Aplicada:", p.name)


if __name__ == "__main__":
    main()
