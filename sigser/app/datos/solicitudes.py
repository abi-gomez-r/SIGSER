"""Postulaciones (tabla solicitudes), asignaciones, historial y observaciones (capa de datos)."""
import mysql.connector

from app.datos.db import get_db, query_all, query_one

_ORDEN_ESTADOS = "FIELD(s.estado,'enviada','en_revision','aprobada','rechazada','cancelada')"


def proyectos_abiertos(tipo, id_estudiante=0):
    """Proyectos abiertos de una modalidad, con lugares libres y la postulación del estudiante."""
    return query_all(
        """SELECT p.id_proyecto, p.titulo, p.descripcion, p.cupo, em.razon_social,
                  p.cupo - (SELECT COUNT(*) FROM asignaciones a
                            WHERE a.id_proyecto = p.id_proyecto
                              AND a.estado IN ('activa','concluida')) AS lugares,
                  (SELECT s.estado FROM solicitudes s
                   WHERE s.id_proyecto = p.id_proyecto AND s.id_estudiante = %s) AS mi_estado
           FROM proyectos p JOIN empresas em ON em.id_empresa = p.id_empresa
           WHERE p.tipo = %s AND p.estado = 'abierto' ORDER BY p.titulo""",
        (id_estudiante, tipo))


def proyecto(id_proyecto):
    return query_one(
        """SELECT p.id_proyecto, p.tipo, p.estado, p.cupo,
                  p.cupo - (SELECT COUNT(*) FROM asignaciones a
                            WHERE a.id_proyecto = p.id_proyecto
                              AND a.estado IN ('activa','concluida')) AS lugares
           FROM proyectos p WHERE p.id_proyecto = %s""", (id_proyecto,))


def asignacion_activa(id_estudiante):
    return query_one(
        """SELECT a.id_asignacion, a.id_solicitud, p.tipo, p.titulo
           FROM asignaciones a JOIN proyectos p ON p.id_proyecto = a.id_proyecto
           WHERE a.id_estudiante = %s AND a.estado = 'activa'""", (id_estudiante,))


def solicitud_existente(id_estudiante, id_proyecto):
    return query_one("SELECT id_solicitud FROM solicitudes WHERE id_estudiante = %s AND id_proyecto = %s",
                     (id_estudiante, id_proyecto))


def postulaciones_de(id_estudiante, tipo):
    return query_all(
        """SELECT s.id_solicitud, s.estado, s.fecha_solicitud, p.titulo, em.razon_social
           FROM solicitudes s JOIN proyectos p ON p.id_proyecto = s.id_proyecto
                              JOIN empresas em ON em.id_empresa = p.id_empresa
           WHERE s.id_estudiante = %s AND p.tipo = %s ORDER BY s.fecha_solicitud DESC""",
        (id_estudiante, tipo))


def listar(tipo, estado=None):
    sql = f"""SELECT s.id_solicitud, s.estado, s.fecha_solicitud, u.nombre AS estudiante,
                     e.num_control, p.titulo, em.razon_social
              FROM solicitudes s JOIN estudiantes e ON e.id_estudiante = s.id_estudiante
                                 JOIN usuarios u ON u.id_usuario = e.id_usuario
                                 JOIN proyectos p ON p.id_proyecto = s.id_proyecto
                                 JOIN empresas em ON em.id_empresa = p.id_empresa
              WHERE p.tipo = %s"""
    params = [tipo]
    if estado:
        sql += " AND s.estado = %s"
        params.append(estado)
    return query_all(sql + f" ORDER BY {_ORDEN_ESTADOS}, s.fecha_solicitud DESC", tuple(params))


def conteos(tipo):
    filas = query_all("""SELECT s.estado, COUNT(*) AS n FROM solicitudes s
                         JOIN proyectos p ON p.id_proyecto = s.id_proyecto
                         WHERE p.tipo = %s GROUP BY s.estado""", (tipo,))
    return {f["estado"]: f["n"] for f in filas}


def obtener(id_solicitud):
    return query_one(
        """SELECT s.id_solicitud, s.estado, s.fecha_solicitud, p.id_proyecto, p.tipo, p.titulo,
                  p.descripcion, p.cupo, em.razon_social, e.id_estudiante, e.num_control, e.carrera,
                  e.semestre, u.nombre AS estudiante, rv.nombre AS revisor
           FROM solicitudes s JOIN proyectos p ON p.id_proyecto = s.id_proyecto
                              JOIN empresas em ON em.id_empresa = p.id_empresa
                              JOIN estudiantes e ON e.id_estudiante = s.id_estudiante
                              JOIN usuarios u ON u.id_usuario = e.id_usuario
                              LEFT JOIN usuarios rv ON rv.id_usuario = s.id_revisor
           WHERE s.id_solicitud = %s""", (id_solicitud,))


def historial(id_solicitud):
    return query_all("""SELECT h.estado_anterior, h.estado_nuevo, h.fecha, u.nombre
                        FROM historial_estados h JOIN usuarios u ON u.id_usuario = h.id_usuario
                        WHERE h.id_solicitud = %s ORDER BY h.id_historial""", (id_solicitud,))


def observaciones(id_solicitud):
    return query_all("""SELECT o.texto, o.fecha, u.nombre FROM observaciones o
                        JOIN usuarios u ON u.id_usuario = o.id_usuario
                        WHERE o.id_solicitud = %s AND o.id_documento IS NULL
                        ORDER BY o.id_observacion""", (id_solicitud,))


def crear_solicitud(id_estudiante, id_proyecto, id_usuario):
    """Inserta la postulación y su primer registro de historial. None si ya existía."""
    db = get_db()
    cur = db.cursor()
    try:
        cur.execute("INSERT INTO solicitudes (id_estudiante, id_proyecto) VALUES (%s, %s)",
                    (id_estudiante, id_proyecto))
        id_solicitud = cur.lastrowid
        cur.execute("""INSERT INTO historial_estados (id_solicitud, estado_anterior, estado_nuevo, id_usuario)
                       VALUES (%s, NULL, 'enviada', %s)""", (id_solicitud, id_usuario))
        db.commit()
        return id_solicitud
    except mysql.connector.IntegrityError as e:
        db.rollback()
        if e.errno == 1062:
            return None
        raise
    except mysql.connector.Error:
        db.rollback()
        raise
    finally:
        cur.close()


def aplicar_decision(id_solicitud, estado_esperado, estado_nuevo, id_usuario,
                     observacion=None, es_revision=True):
    """Cambia el estado de una postulación en UNA transacción. Devuelve un código:
    'ok', 'estado_cambio' (otro usuario ya la modificó), 'sin_lugares' o 'asignacion_activa'.
    Al aprobar, crea la asignación; el cupo y la regla de una asignación activa se revisan con
    el proyecto bloqueado, y el índice único de la base es la última barrera."""
    db = get_db()
    cur = db.cursor(dictionary=True)
    try:
        cur.execute("SELECT estado, id_estudiante, id_proyecto FROM solicitudes "
                    "WHERE id_solicitud = %s FOR UPDATE", (id_solicitud,))
        s = cur.fetchone()
        if not s or s["estado"] != estado_esperado:
            db.rollback()
            return "estado_cambio"
        if estado_nuevo == "aprobada":
            cur.execute("SELECT cupo FROM proyectos WHERE id_proyecto = %s FOR UPDATE", (s["id_proyecto"],))
            cupo = cur.fetchone()["cupo"]
            cur.execute("""SELECT COUNT(*) AS n FROM asignaciones
                           WHERE id_proyecto = %s AND estado IN ('activa','concluida')""", (s["id_proyecto"],))
            if cur.fetchone()["n"] >= cupo:
                db.rollback()
                return "sin_lugares"
            cur.execute("SELECT 1 FROM asignaciones WHERE id_estudiante = %s AND estado = 'activa'",
                        (s["id_estudiante"],))
            if cur.fetchone():
                db.rollback()
                return "asignacion_activa"
            cur.execute("""INSERT INTO asignaciones (id_solicitud, id_estudiante, id_proyecto, estado)
                           VALUES (%s, %s, %s, 'activa')""",
                        (id_solicitud, s["id_estudiante"], s["id_proyecto"]))
        if es_revision:
            cur.execute("UPDATE solicitudes SET estado = %s, id_revisor = %s WHERE id_solicitud = %s",
                        (estado_nuevo, id_usuario, id_solicitud))
        else:
            cur.execute("UPDATE solicitudes SET estado = %s WHERE id_solicitud = %s",
                        (estado_nuevo, id_solicitud))
        cur.execute("""INSERT INTO historial_estados (id_solicitud, estado_anterior, estado_nuevo, id_usuario)
                       VALUES (%s, %s, %s, %s)""", (id_solicitud, estado_esperado, estado_nuevo, id_usuario))
        if observacion:
            cur.execute("INSERT INTO observaciones (id_solicitud, id_usuario, texto) VALUES (%s, %s, %s)",
                        (id_solicitud, id_usuario, observacion))
        db.commit()
        return "ok"
    except mysql.connector.IntegrityError as e:
        db.rollback()
        if e.errno == 1062:  # índice único: ya hay una asignación activa para ese estudiante
            return "asignacion_activa"
        raise
    except mysql.connector.Error:
        db.rollback()
        raise
    finally:
        cur.close()


def elegibilidad_modalidad(id_estudiante, tipo):
    """Evalúa requisitos secuenciales con datos persistidos; no confía en el navegador."""
    estudiante = query_one(
        "SELECT total_creditos, seguro_facultativo_vigente FROM estudiantes WHERE id_estudiante=%s",
        (id_estudiante,))
    if not estudiante:
        return {"puede": False, "motivos": ["No existe una ficha académica asociada."]}
    motivos = []
    if tipo == "servicio_social":
        if estudiante["total_creditos"] is None or estudiante["total_creditos"] < 175:
            motivos.append("Se requieren al menos 175 créditos académicos.")
        return {"puede": not motivos, "motivos": motivos,
                "horas_requeridas": 500}
    if tipo == "residencia":
        social = query_one(
            """SELECT a.id_asignacion,a.estado,
                      COALESCE(SUM(CASE WHEN b.estado='validada' THEN b.horas ELSE 0 END),0) horas
               FROM asignaciones a JOIN proyectos p ON p.id_proyecto=a.id_proyecto
               LEFT JOIN bitacora_horas b ON b.id_asignacion=a.id_asignacion
               WHERE a.id_estudiante=%s AND p.tipo='servicio_social'
               GROUP BY a.id_asignacion,a.estado ORDER BY a.id_asignacion DESC LIMIT 1""",
            (id_estudiante,))
        if not social or social["estado"] != "concluida" or float(social["horas"]) < 500:
            motivos.append("Debes concluir el Servicio Social y contar con 500 horas validadas antes de iniciar Residencias.")
        if not estudiante["seguro_facultativo_vigente"]:
            motivos.append("Debes contar con seguro facultativo vigente y validado.")
        return {"puede": not motivos, "motivos": motivos,
                "horas_requeridas": 600}
    return {"puede": False, "motivos": ["Modalidad no válida."]}
