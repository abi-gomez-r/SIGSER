"""Aplicación ordenada de migraciones SQL (carpeta /migraciones).

Reglas:
- Los archivos se llaman NNN_descripcion.sql y se aplican en orden numérico.
- Cada migración aplicada queda registrada en la tabla schema_migraciones y no se repite.
- En un archivo con triggers o procedimientos (que contienen ';' internos) separa cada
  sentencia con una línea que contenga solo:  -- @@
- Nunca se aplica una migración sin antes generar un respaldo (lo exige scripts/migrar.py).
"""
import re
from pathlib import Path

CARPETA = Path(__file__).resolve().parent.parent.parent / "migraciones"
PATRON_ARCHIVO = re.compile(r"^\d{3}_[a-z0-9_]+\.sql$")
SEPARADOR = "-- @@"


def listar_archivos(carpeta=CARPETA):
    """Archivos de migración válidos, ordenados por su número."""
    return sorted(p for p in Path(carpeta).glob("*.sql") if PATRON_ARCHIVO.match(p.name))


def dividir_sentencias(texto):
    """Divide un script en sentencias ejecutables una por una."""
    if SEPARADOR in texto:
        trozos = [t.strip() for t in re.split(rf"^\s*{re.escape(SEPARADOR)}\s*$", texto, flags=re.M)]
    else:
        # Modo simple: quita comentarios de línea y separa por ';' (no usar ';' dentro de textos)
        sin_comentarios = "\n".join(l for l in texto.splitlines() if not l.strip().startswith("--"))
        trozos = [t.strip() for t in sin_comentarios.split(";")]
    return [t.rstrip(";").strip() for t in trozos if t.rstrip(";").strip()]


def asegurar_tabla_control(conexion):
    cur = conexion.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS schema_migraciones (
                     version VARCHAR(100) PRIMARY KEY,
                     aplicada_en TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    conexion.commit()
    cur.close()


def pendientes(conexion, carpeta=CARPETA):
    """Archivos que todavía no se han aplicado."""
    asegurar_tabla_control(conexion)
    cur = conexion.cursor()
    cur.execute("SELECT version FROM schema_migraciones")
    hechas = {fila[0] for fila in cur.fetchall()}
    cur.close()
    return [p for p in listar_archivos(carpeta) if p.name not in hechas]


def aplicar(conexion, archivo):
    """Ejecuta un archivo y lo registra. Si falla a la mitad, restaurar desde el respaldo."""
    cur = conexion.cursor()
    try:
        for sentencia in dividir_sentencias(Path(archivo).read_text(encoding="utf-8")):
            cur.execute(sentencia)
        cur.execute("INSERT INTO schema_migraciones (version) VALUES (%s)", (Path(archivo).name,))
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        cur.close()
