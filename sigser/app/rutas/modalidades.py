"""Servicio social y Residencias profesionales: proyectos disponibles y postulaciones (RF-12 a RF-16).

Cada modalidad tiene su propia sección (/servicio-social/ y /residencias/).
- Estudiante: ve los proyectos abiertos de la modalidad, se postula y sigue sus postulaciones.
- Coordinador: revisa y decide (aprobar, rechazar, poner en revisión).
- Jefe de carrera y personal administrativo: solo consultan.
"""
import mysql.connector
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from app.datos import estudiantes as datos_est
from app.datos import solicitudes as datos
from app.servicios import solicitudes as reglas
from app.servicios.modalidades import CONVERTIDOR, datos_de
from app.servicios.permisos import COORDINADOR, ESTUDIANTE, JEFE_CARRERA, PERSONAL_ADMIN, roles_required
from app.servicios.registro import registrar_error, registrar_evento

bp = Blueprint("modalidades", __name__)
VER = (ESTUDIANTE, COORDINADOR, JEFE_CARRERA, PERSONAL_ADMIN)
ESTADOS = ("enviada", "en_revision", "aprobada", "rechazada", "cancelada")
BASE = f"/<{CONVERTIDOR}:modalidad>"


def _id_estudiante():
    """Id de la ficha del estudiante en sesión. Una cuenta de estudiante sin ficha no puede operar."""
    id_est = datos_est.id_estudiante_de_usuario(session["id_usuario"])
    if not id_est:
        abort(403)
    return id_est


def _solicitud_de_modalidad(modalidad, id_solicitud):
    s = datos.obtener(id_solicitud)
    if not s or s["tipo"] != datos_de(modalidad)["tipo"]:
        abort(404)
    return s


def _exigir_propiedad(s):
    """Un estudiante solo puede tocar sus propias postulaciones."""
    if session["rol"] == ESTUDIANTE and s["id_estudiante"] != _id_estudiante():
        registrar_evento("acceso_denegado", recurso=f"solicitud:{s['id_solicitud']}")
        abort(403)


@bp.route(BASE + "/")
@roles_required(*VER)
def hub(modalidad):
    m = datos_de(modalidad)
    if session["rol"] == ESTUDIANTE:
        id_est = _id_estudiante()
        asignacion = datos.asignacion_activa(id_est)
        return render_template(
            "modalidad_estudiante.html", modalidad=modalidad, m=m,
            proyectos=datos.proyectos_abiertos(m["tipo"], id_est),
            postulaciones=datos.postulaciones_de(id_est, m["tipo"]),
            asignacion=asignacion,
            asignacion_aqui=bool(asignacion and asignacion["tipo"] == m["tipo"]),
            elegibilidad=datos.elegibilidad_modalidad(id_est, m["tipo"]))
    estado = request.args.get("estado")
    estado = estado if estado in ESTADOS else None
    return render_template("modalidad_personal.html", modalidad=modalidad, m=m,
                           filas=datos.listar(m["tipo"], estado), conteos=datos.conteos(m["tipo"]),
                           estado_actual=estado, estados=ESTADOS)


@bp.route(BASE + "/proyectos/<int:id_proyecto>/postular", methods=["POST"])
@roles_required(ESTUDIANTE)
def postular(modalidad, id_proyecto):
    id_est = _id_estudiante()
    try:
        ok, mensaje = reglas.postular(id_est, session["id_usuario"], datos_de(modalidad)["tipo"], id_proyecto)
    except mysql.connector.Error as e:
        registrar_error("postular", e)
        ok, mensaje = False, "No se pudo registrar la postulación. Intenta de nuevo."
    registrar_evento("postulacion_creada" if ok else "postulacion_rechazada",
                     id_proyecto=id_proyecto, modalidad=modalidad)
    flash(mensaje, "success" if ok else "warning")
    return redirect(url_for("modalidades.hub", modalidad=modalidad))


@bp.route(BASE + "/postulaciones/<int:id_solicitud>")
@roles_required(*VER)
def detalle(modalidad, id_solicitud):
    s = _solicitud_de_modalidad(modalidad, id_solicitud)
    _exigir_propiedad(s)
    return render_template(
        "postulacion_detalle.html", modalidad=modalidad, m=datos_de(modalidad), s=s,
        historial=datos.historial(id_solicitud), observaciones=datos.observaciones(id_solicitud),
        puede_decidir=session["rol"] == COORDINADOR and s["estado"] in reglas.TRANSICIONES,
        puede_cancelar=session["rol"] == ESTUDIANTE and reglas.puede_transicionar(s["estado"], "cancelada"),
        transiciones=reglas.TRANSICIONES.get(s["estado"], set()))


@bp.route(BASE + "/postulaciones/<int:id_solicitud>/decision", methods=["POST"])
@roles_required(COORDINADOR)
def decision(modalidad, id_solicitud):
    s = _solicitud_de_modalidad(modalidad, id_solicitud)
    accion = request.form.get("accion", "")
    try:
        ok, mensaje = reglas.decidir(s, accion, request.form.get("observacion", ""), session["id_usuario"])
    except mysql.connector.Error as e:
        registrar_error("postulacion_decidir", e)
        ok, mensaje = False, "No se pudo guardar la decisión. Intenta de nuevo."
    registrar_evento("postulacion_decision", id_solicitud=id_solicitud, accion=accion,
                     resultado="ok" if ok else "rechazada")
    flash(mensaje, "success" if ok else "warning")
    return redirect(url_for("modalidades.detalle", modalidad=modalidad, id_solicitud=id_solicitud))


@bp.route(BASE + "/postulaciones/<int:id_solicitud>/cancelar", methods=["POST"])
@roles_required(ESTUDIANTE)
def cancelar(modalidad, id_solicitud):
    s = _solicitud_de_modalidad(modalidad, id_solicitud)
    _exigir_propiedad(s)
    try:
        ok, mensaje = reglas.cancelar(s, session["id_usuario"])
    except mysql.connector.Error as e:
        registrar_error("postulacion_cancelar", e)
        ok, mensaje = False, "No se pudo cancelar la postulación."
    registrar_evento("postulacion_cancelada", id_solicitud=id_solicitud, resultado="ok" if ok else "rechazada")
    flash(mensaje, "success" if ok else "warning")
    return redirect(url_for("modalidades.hub", modalidad=modalidad))
