"""Cifras del panel de inicio (solo consultas de lectura)."""
from app.datos.db import query_one


def total_estudiantes():
    return query_one("SELECT COUNT(*) AS n FROM estudiantes")["n"]


def cuentas():
    return query_one("""SELECT COUNT(*) AS total, COALESCE(SUM(activo), 0) AS activas,
                               COALESCE(SUM(debe_cambiar_password), 0) AS temporales
                        FROM usuarios""")


def resumen_de_estudiante(id_estudiante, tipo):
    """Postulaciones, asignación activa y reportes del estudiante en una modalidad."""
    return query_one(
        """SELECT
             (SELECT COUNT(*) FROM solicitudes s JOIN proyectos p ON p.id_proyecto = s.id_proyecto
              WHERE s.id_estudiante = %(e)s AND p.tipo = %(t)s) AS postulaciones,
             (SELECT p.titulo FROM asignaciones a JOIN proyectos p ON p.id_proyecto = a.id_proyecto
              WHERE a.id_estudiante = %(e)s AND a.estado = 'activa' AND p.tipo = %(t)s LIMIT 1) AS asignacion,
             (SELECT COUNT(*) FROM documentos d JOIN solicitudes s ON s.id_solicitud = d.id_solicitud
              JOIN proyectos p ON p.id_proyecto = s.id_proyecto
              WHERE s.id_estudiante = %(e)s AND p.tipo = %(t)s AND d.tipo = 'reporte_avance') AS reportes""",
        {"e": id_estudiante, "t": tipo})
