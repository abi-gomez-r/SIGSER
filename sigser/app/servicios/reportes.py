"""Validación y almacenamiento privado de reportes de avance en PDF."""
import io
import math
import uuid
from pathlib import Path

from flask import current_app
from pypdf import PdfReader
from werkzeug.utils import secure_filename

RAIZ = Path(__file__).resolve().parent.parent.parent
TITULO_MIN, TITULO_MAX = 3, 120
OBSERVACION_MAX = 1000


def raiz_almacenamiento():
    carpeta = Path(current_app.config["ALMACENAMIENTO_DIR"])
    return (carpeta if carpeta.is_absolute() else RAIZ / carpeta).resolve()


def validar_reporte(archivo, titulo):
    """Devuelve (errores, contenido). El contenido solo se entrega si todo es válido.
    No se confía en el nombre ni en el tipo que declara el navegador: se revisa el contenido."""
    errores = []
    titulo = (titulo or "").strip()
    if not (TITULO_MIN <= len(titulo) <= TITULO_MAX):
        errores.append(f"El título debe tener entre {TITULO_MIN} y {TITULO_MAX} caracteres.")
    if not archivo or not archivo.filename:
        errores.append("Selecciona un archivo PDF.")
        return errores, None
    if not archivo.filename.lower().endswith(".pdf"):
        errores.append("El archivo debe tener extensión .pdf.")
        return errores, None
    maximo = current_app.config["REPORTE_MAX_MB"] * 1024 * 1024
    contenido = archivo.read(maximo + 1)
    if not contenido:
        errores.append("El archivo está vacío.")
    elif len(contenido) > maximo:
        errores.append(f"El archivo supera el máximo de {current_app.config['REPORTE_MAX_MB']} MB.")
    elif not contenido.startswith(b"%PDF-"):
        errores.append("El archivo no es un PDF válido.")
    else:
        try:
            lector = PdfReader(io.BytesIO(contenido))
            if lector.is_encrypted:
                errores.append("El PDF está protegido con contraseña; sube una versión sin protección.")
            elif len(lector.pages) < 1:
                errores.append("El PDF no tiene páginas.")
        except Exception:  # pypdf lanza distintos errores según el daño del archivo
            errores.append("El archivo no es un PDF válido o está dañado.")
    return errores, (contenido if not errores else None)


def nombre_para_mostrar(archivo):
    return (secure_filename(archivo.filename) or "reporte.pdf")[:200]


def guardar(contenido, id_solicitud):
    """Guarda el PDF con un nombre aleatorio fuera de static. Devuelve la ruta relativa."""
    relativa = Path("reportes") / str(id_solicitud) / f"{uuid.uuid4().hex}.pdf"
    destino = raiz_almacenamiento() / relativa
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(contenido)
    return relativa.as_posix()


def tamano_kb(contenido):
    return max(1, math.ceil(len(contenido) / 1024))


def ruta_segura(relativa):
    """Ruta absoluta del archivo si está dentro del almacenamiento privado; si no, None."""
    base = raiz_almacenamiento()
    if not relativa:
        return None
    texto = str(relativa).strip().replace("\\", "/")
    ruta = Path(texto)
    if not texto or ruta.is_absolute() or ruta.drive:
        return None
    partes = [parte for parte in texto.split("/") if parte not in ("", ".")]
    if ".." in partes:
        return None
    destino = (base / Path(*partes)).resolve()
    if base in destino.parents and destino.is_file():
        return destino
    return None
