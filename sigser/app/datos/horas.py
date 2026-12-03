"""Consultas y escritura transaccional del registro diario de horas de SIGSER."""
from datetime import date
from decimal import Decimal, InvalidOperation

from app.datos.db import get_db, query_all, query_one


def mis_asignaciones_estudiante(id_usuario):
    return query_all("""SELECT a.id_asignacion, p.titulo, p.tipo, p.horas_requeridas,
                              em.razon_social
                       FROM asignaciones a
                       JOIN estudiantes e ON e.id_estudiante=a.id_estudiante
                       JOIN proyectos p ON p.id_proyecto=a.id_proyecto
                       JOIN empresas em ON em.id_empresa=p.id_empresa
                       WHERE e.id_usuario=%s AND a.estado='activa'
                       ORDER BY a.id_asignacion DESC""", (id_usuario,))


def mis_asignaciones_empresa(id_usuario):
    return query_all("""SELECT a.id_asignacion, p.titulo, p.tipo, p.horas_requeridas,
                              u.nombre AS estudiante, e.num_control
                       FROM asignaciones a
                       JOIN proyectos p ON p.id_proyecto=a.id_proyecto
                       JOIN empresas em ON em.id_empresa=p.id_empresa
                       JOIN estudiantes e ON e.id_estudiante=a.id_estudiante
                       JOIN usuarios u ON u.id_usuario=e.id_usuario
                       WHERE em.id_usuario=%s AND a.estado='activa'
                       ORDER BY u.nombre, a.id_asignacion""", (id_usuario,))


def asignacion_autorizada(id_asignacion, id_usuario, rol):
    sql = """SELECT a.id_asignacion, a.estado, p.horas_requeridas, p.titulo,
                    p.tipo, u.nombre AS estudiante, em.razon_social
             FROM asignaciones a
             JOIN proyectos p ON p.id_proyecto=a.id_proyecto
             JOIN empresas em ON em.id_empresa=p.id_empresa
             JOIN estudiantes e ON e.id_estudiante=a.id_estudiante
             JOIN usuarios u ON u.id_usuario=e.id_usuario
             WHERE a.id_asignacion=%s AND """
    if rol == 'estudiante':
        sql += "e.id_usuario=%s"
    elif rol == 'empresa':
        sql += "em.id_usuario=%s"
    else:
        return None
    return query_one(sql, (id_asignacion, id_usuario))


def registros(id_asignacion):
    return query_all("""SELECT b.id_registro, b.fecha, b.horas, b.actividad, b.estado, b.origen,
                              uc.nombre AS capturista, uv.nombre AS validador
                       FROM bitacora_horas b
                       LEFT JOIN usuarios uc ON uc.id_usuario=b.id_capturista
                       LEFT JOIN usuarios uv ON uv.id_usuario=b.id_validador
                       WHERE b.id_asignacion=%s
                       ORDER BY b.fecha DESC, b.id_registro DESC""", (id_asignacion,))


def resumen(id_asignacion):
    return query_one("""SELECT p.horas_requeridas,
                        COALESCE(SUM(CASE WHEN b.estado='validada' THEN b.horas ELSE 0 END),0) validadas,
                        COALESCE(SUM(CASE WHEN b.estado='pendiente' THEN b.horas ELSE 0 END),0) pendientes
                        FROM asignaciones a
                        JOIN proyectos p ON p.id_proyecto=a.id_proyecto
                        LEFT JOIN bitacora_horas b ON b.id_asignacion=a.id_asignacion
                        WHERE a.id_asignacion=%s GROUP BY p.horas_requeridas""", (id_asignacion,))


def guardar(id_asignacion, id_usuario, rol, fecha_txt, horas_txt, actividad):
    try:
        jornada = date.fromisoformat(fecha_txt)
        horas = Decimal(horas_txt)
    except (TypeError, ValueError, InvalidOperation):
        return False, 'Fecha u horas inválidas.'
    if jornada > date.today():
        return False, 'No puedes registrar una fecha futura.'
    if horas.is_nan() or horas.is_infinite() or horas.as_tuple().exponent < -1 or not (Decimal('0') < horas <= Decimal('12')):
        return False, 'Las horas deben estar entre 0.1 y 12, con máximo un decimal.'
    actividad = actividad.strip()
    if not 5 <= len(actividad) <= 300:
        return False, 'Describe la actividad realizada (entre 5 y 300 caracteres).'
    db = get_db()
    cur = db.cursor(dictionary=True)
    try:
        # Bloqueo serializa capturas simultáneas de una misma asignación.
        cur.execute("""SELECT a.id_asignacion, a.estado, p.horas_requeridas
                       FROM asignaciones a JOIN proyectos p ON p.id_proyecto=a.id_proyecto
                       JOIN empresas em ON em.id_empresa=p.id_empresa
                       JOIN estudiantes e ON e.id_estudiante=a.id_estudiante
                       WHERE a.id_asignacion=%s AND
                             ((%s='estudiante' AND e.id_usuario=%s) OR
                              (%s='empresa' AND em.id_usuario=%s)) FOR UPDATE""",
                    (id_asignacion, rol, id_usuario, rol, id_usuario))
        a = cur.fetchone()
        if not a or a['estado'] != 'activa':
            db.rollback()
            return False, 'No tienes una asignación activa autorizada.'
        cur.execute("""SELECT COALESCE(SUM(horas),0) AS total FROM bitacora_horas
                       WHERE id_asignacion=%s AND fecha=%s AND estado<>'rechazada'""",
                    (id_asignacion, jornada))
        if Decimal(str(cur.fetchone()['total'])) + horas > Decimal('12'):
            db.rollback()
            return False, 'Las horas de esa fecha excederían el máximo de 12.'
        cur.execute("""SELECT COALESCE(SUM(horas),0) AS total FROM bitacora_horas
                       WHERE id_asignacion=%s AND estado<>'rechazada'""", (id_asignacion,))
        if Decimal(str(cur.fetchone()['total'])) + horas > Decimal(str(a['horas_requeridas'])):
            db.rollback()
            return False, 'El registro supera las horas requeridas, contando las pendientes.'
        estado = 'validada' if rol == 'empresa' else 'pendiente'
        validador = id_usuario if rol == 'empresa' else None
        cur.execute("""INSERT INTO bitacora_horas
                       (id_asignacion,fecha,horas,actividad,estado,id_validador,id_capturista,origen)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (id_asignacion, jornada, horas, actividad, estado, validador, id_usuario, rol))
        db.commit()
        return True, 'Jornada validada y registrada.' if rol == 'empresa' else 'Jornada enviada a validación de la empresa.'
    except Exception:
        db.rollback()
        raise
    finally:
        cur.close()


def revisar(id_registro, id_usuario, aceptar):
    db = get_db()
    cur = db.cursor(dictionary=True)
    try:
        cur.execute("""SELECT b.id_registro,b.id_asignacion,b.estado,a.estado AS estado_asignacion
                       FROM bitacora_horas b
                       JOIN asignaciones a ON a.id_asignacion=b.id_asignacion
                       JOIN proyectos p ON p.id_proyecto=a.id_proyecto
                       JOIN empresas em ON em.id_empresa=p.id_empresa
                       WHERE b.id_registro=%s AND em.id_usuario=%s FOR UPDATE""",
                    (id_registro, id_usuario))
        r = cur.fetchone()
        if not r:
            db.rollback()
            return False, 'No tienes acceso a ese registro.'
        if r['estado'] != 'pendiente' or r['estado_asignacion'] != 'activa':
            db.rollback()
            return False, 'Este registro ya fue revisado o la asignación no está activa.'
        nuevo = 'validada' if aceptar else 'rechazada'
        cur.execute("UPDATE bitacora_horas SET estado=%s,id_validador=%s WHERE id_registro=%s AND estado='pendiente'",
                    (nuevo, id_usuario, id_registro))
        db.commit()
        return True, 'Horas validadas.' if aceptar else 'Horas rechazadas.'
    except Exception:
        db.rollback()
        raise
    finally:
        cur.close()
