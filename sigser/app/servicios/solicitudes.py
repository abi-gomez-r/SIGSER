"""Reglas de las postulaciones de estudiantes a proyectos (RF-12 a RF-16).

Estados: enviada -> en_revision -> aprobada | rechazada; el estudiante puede cancelar
mientras esté enviada o en_revision. Aprobada, rechazada y cancelada son estados finales.
Decide el coordinador (provisional hasta ratificar la política institucional).
"""
import mysql.connector

from app.datos import solicitudes as datos

TRANSICIONES = {
    "enviada": {"en_revision", "aprobada", "rechazada", "cancelada"},
    "en_revision": {"aprobada", "rechazada", "cancelada"},
}
ACCIONES = {"revision": "en_revision", "aprobar": "aprobada", "rechazar": "rechazada"}
OBSERVACION_MAX = 1000

_MENSAJES_CODIGO = {
    "estado_cambio": "La postulación ya fue modificada por otra persona. Revisa su estado actual.",
    "sin_lugares": "El proyecto ya no tiene lugares disponibles.",
    "asignacion_activa": "El estudiante ya tiene una asignación activa; no se puede aprobar otra.",
}


def puede_transicionar(actual, nuevo):
    return nuevo in TRANSICIONES.get(actual, set())


def postular(id_estudiante, id_usuario, tipo, id_proyecto):
    """Devuelve (ok, mensaje)."""
    elegibilidad = datos.elegibilidad_modalidad(id_estudiante, tipo)
    if not elegibilidad["puede"]:
        return False, "No puedes iniciar esta modalidad: " + " ".join(elegibilidad["motivos"])
    proyecto = datos.proyecto(id_proyecto)
    if not proyecto or proyecto["tipo"] != tipo:
        return False, "El proyecto no existe en esta modalidad."
    if proyecto["estado"] != "abierto":
        return False, "El proyecto ya no está abierto."
    if datos.asignacion_activa(id_estudiante):
        return False, "Ya tienes una asignación activa; no puedes postularte a otro proyecto."
    if datos.solicitud_existente(id_estudiante, id_proyecto):
        return False, "Ya te postulaste a este proyecto."
    if proyecto["lugares"] <= 0:
        return False, "El proyecto no tiene lugares disponibles."
    if datos.crear_solicitud(id_estudiante, id_proyecto, id_usuario) is None:
        return False, "Ya te postulaste a este proyecto."
    return True, "Postulación enviada. Podrás seguir su estado en esta página."


def decidir(solicitud, accion, observacion, id_usuario):
    """Decisión del coordinador sobre una postulación. Devuelve (ok, mensaje)."""
    nuevo = ACCIONES.get(accion)
    if not nuevo:
        return False, "Acción no válida."
    if not puede_transicionar(solicitud["estado"], nuevo):
        return False, "Esa acción no es posible con el estado actual de la postulación."
    observacion = (observacion or "").strip()
    if len(observacion) > OBSERVACION_MAX:
        return False, f"La observación no puede pasar de {OBSERVACION_MAX} caracteres."
    if nuevo == "rechazada" and len(observacion) < 5:
        return False, "Al rechazar debes escribir el motivo (al menos 5 caracteres)."
    codigo = datos.aplicar_decision(solicitud["id_solicitud"], solicitud["estado"], nuevo,
                                    id_usuario, observacion or None)
    if codigo != "ok":
        return False, _MENSAJES_CODIGO[codigo]
    return True, {"en_revision": "La postulación quedó en revisión.",
                  "aprobada": "Postulación aprobada y asignación creada.",
                  "rechazada": "Postulación rechazada."}[nuevo]


def cancelar(solicitud, id_usuario):
    """El estudiante retira su postulación. Devuelve (ok, mensaje)."""
    if not puede_transicionar(solicitud["estado"], "cancelada"):
        return False, "Esta postulación ya no se puede cancelar."
    codigo = datos.aplicar_decision(solicitud["id_solicitud"], solicitud["estado"], "cancelada",
                                    id_usuario, es_revision=False)
    if codigo != "ok":
        return False, _MENSAJES_CODIGO[codigo]
    return True, "Postulación cancelada."
