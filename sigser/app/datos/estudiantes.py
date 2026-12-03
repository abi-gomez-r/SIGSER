"""Consultas de lectura de la ficha del estudiante (capa de datos)."""
from app.datos.db import execute, query_one

_FICHA = """SELECT e.id_estudiante, e.id_usuario, e.num_control, e.carrera, e.semestre, e.telefono,
                   e.total_creditos, e.asesor_interno, e.asesor_externo,
                   e.nss, e.seguro_facultativo_vigente,
                   u.nombre, u.correo, u.activo
            FROM estudiantes e JOIN usuarios u ON u.id_usuario = e.id_usuario """


def obtener_ficha(id_estudiante):
    return query_one(_FICHA + "WHERE e.id_estudiante = %s", (id_estudiante,))


def obtener_ficha_de_usuario(id_usuario):
    return query_one(_FICHA + "WHERE e.id_usuario = %s", (id_usuario,))


def id_estudiante_de_usuario(id_usuario):
    fila = query_one("SELECT id_estudiante FROM estudiantes WHERE id_usuario = %s", (id_usuario,))
    return fila["id_estudiante"] if fila else None


def actualizar_telefono(id_usuario, telefono):
    execute("UPDATE estudiantes SET telefono = %s WHERE id_usuario = %s", (telefono, id_usuario))
