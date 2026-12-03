"""Respaldo de la base de datos con mysqldump (RNF-20).

Los respaldos contienen datos personales: se guardan en /respaldos, que está en .gitignore.
La contraseña se pasa por variable de entorno (MYSQL_PWD) para no mostrarla en la lista de procesos.
"""
import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
CARPETA = RAIZ / "respaldos"


def respaldar(db_config, etiqueta="manual"):
    """Genera un .sql con estructura, datos, triggers y rutinas. Devuelve la ruta del archivo."""
    if not shutil.which("mysqldump"):
        raise RuntimeError("No se encontró 'mysqldump'. Instala el cliente de MySQL y agrégalo al PATH.")
    CARPETA.mkdir(exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = CARPETA / f"{db_config['database']}_{etiqueta}_{marca}.sql"
    entorno = dict(os.environ, MYSQL_PWD=db_config.get("password", ""))
    comando = ["mysqldump", f"--host={db_config['host']}", f"--port={db_config['port']}",
               f"--user={db_config['user']}", "--single-transaction", "--routines", "--triggers",
               f"--result-file={destino}", db_config["database"]]
    resultado = subprocess.run(comando, env=entorno, capture_output=True, text=True)
    if resultado.returncode != 0:
        destino.unlink(missing_ok=True)
        raise RuntimeError(f"mysqldump falló: {resultado.stderr.strip()}")
    return destino
