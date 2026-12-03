"""Reportes de avance en PDF (tabla documentos, tipo 'reporte_avance'). Capa de datos."""
import mysql.connector

from app.datos.db import get_db, query_all, query_one

TIPO = "reporte_avance"

_BASE = """SELECT d.id_documento, d.id_solicitud, d.titulo, d.nombre_archivo, d.tamano_kb, d.estado,
                  d.subido_en, d.revisado_en, rv.nombre AS revisor, p.tipo, p.titulo AS proyecto,
                  e.id_estudiante, e.num_control, u.nombre AS estudiante,
                  (SELECT o.texto FROM observaciones o WHERE o.id_documento = d.id_documento
                   ORDER BY o.id_observacion DESC LIMIT 1) AS observacion
           FROM documentos d JOIN solicitudes s ON s.id_solicitud = d.id_solicitud
                             JOIN proyectos p ON p.id_proyecto = s.id_proyecto
                             JOIN estudiantes e ON e.id_estudiante = s.id_estudiante
                             JOIN usuarios u ON u.id_usuario = e.id_usuario
                             LEFT JOIN usuarios rv ON rv.id_usuario = d.id_revisor
           WHERE d.tipo = %s """


def asignacion_activa_en(id_estudiante, tipo):
    """Asignación activa del estudiante en una modalidad (necesaria para subir reportes)."""
    return query_one(
        """SELECT a.id_asignacion, a.id_solicitud, p.titulo
           FROM asignaciones a JOIN proyectos p ON p.id_proyecto = a.id_proyecto
           WHERE a.id_estudiante = %s AND a.estado = 'activa' AND p.tipo = %s""",
        (id_estudiante, tipo))


def insertar(id_solicitud, titulo, nombre_archivo, ruta, tamano_kb):
    db = get_db()
    cur = db.cursor()
    try:
        cur.execute("""INSERT INTO documentos (id_solicitud, tipo, titulo, nombre_archivo, ruta, tamano_kb)
                       VALUES (%s, %s, %s, %s, %s, %s)""",
                    (id_solicitud, TIPO, titulo, nombre_archivo, ruta, tamano_kb))
        db.commit()
        return cur.lastrowid
    except mysql.connector.Error:
        db.rollback()
        raise
    finally:
        cur.close()


def de_estudiante(id_estudiante, tipo):
    return query_all(_BASE + "AND e.id_estudiante = %s AND p.tipo = %s ORDER BY d.subido_en DESC",
                     (TIPO, id_estudiante, tipo))


def listar(tipo, estado=None):
    sql, params = _BASE + "AND p.tipo = %s", [TIPO, tipo]
    if estado:
        sql += " AND d.estado = %s"
        params.append(estado)
    return query_all(sql + " ORDER BY FIELD(d.estado,'pendiente','rechazado','aceptado'), d.subido_en DESC",
                     tuple(params))


def contar_pendientes(tipo):
    fila = query_one("""SELECT COUNT(*) AS n FROM documentos d
                        JOIN solicitudes s ON s.id_solicitud = d.id_solicitud
                        JOIN proyectos p ON p.id_proyecto = s.id_proyecto
                        WHERE d.tipo = %s AND d.estado = 'pendiente' AND p.tipo = %s""", (TIPO, tipo))
    return fila["n"]


def obtener(id_documento):
    return query_one(_BASE + "AND d.id_documento = %s", (TIPO, id_documento))


def ruta_de(id_documento):
    fila = query_one("SELECT ruta FROM documentos WHERE id_documento = %s", (id_documento,))
    return fila["ruta"] if fila else None


def revisar(id_documento, estado_nuevo, id_usuario, observacion):
    """Acepta o rechaza un reporte pendiente. Devuelve 'ok' o 'estado_cambio'."""
    db = get_db()
    cur = db.cursor(dictionary=True)
    try:
        cur.execute("SELECT id_solicitud, estado FROM documentos WHERE id_documento = %s FOR UPDATE",
                    (id_documento,))
        d = cur.fetchone()
        if not d or d["estado"] != "pendiente":
            db.rollback()
            return "estado_cambio"
        cur.execute("""UPDATE documentos SET estado = %s, id_revisor = %s, revisado_en = NOW()
                       WHERE id_documento = %s""", (estado_nuevo, id_usuario, id_documento))
        if observacion:
            cur.execute("""INSERT INTO observaciones (id_solicitud, id_documento, id_usuario, texto)
                           VALUES (%s, %s, %s, %s)""", (d["id_solicitud"], id_documento, id_usuario, observacion))
        db.commit()
        return "ok"
    except mysql.connector.Error:
        db.rollback()
        raise
    finally:
        cur.close()
