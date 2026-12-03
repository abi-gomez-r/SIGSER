"""Reportes de avance en PDF (servicio social y residencias).
El estudiante los sube a su asignación activa; coordinador y personal administrativo los revisan."""
import mysql.connector
from flask import (Blueprint, abort, current_app, flash, redirect, render_template, request,
                   send_file, session, url_for)

from app.datos import estudiantes as datos_est
from app.datos import reportes as datos
from app.servicios import reportes as servicio
from app.servicios.modalidades import CONVERTIDOR, datos_de
from app.servicios.permisos import COORDINADOR, ESTUDIANTE, PERSONAL_ADMIN, roles_required
from app.servicios.registro import registrar_error, registrar_evento

bp = Blueprint("reportes", __name__)
REVISAN = (COORDINADOR, PERSONAL_ADMIN)  # el jefe de carrera no accede (decisión provisional)
ESTADOS = ("pendiente", "aceptado", "rechazado")
BASE = f"/<{CONVERTIDOR}:modalidad>/reportes"


def _id_estudiante():
    id_est = datos_est.id_estudiante_de_usuario(session["id_usuario"])
    if not id_est:
        abort(403)
    return id_est


def _vista_estudiante(modalidad, estado_http=200):
    m = datos_de(modalidad)
    id_est = _id_estudiante()
    return render_template("reportes_estudiante.html", modalidad=modalidad, m=m,
                           asignacion=datos.asignacion_activa_en(id_est, m["tipo"]),
                           reportes=datos.de_estudiante(id_est, m["tipo"]),
                           max_mb=current_app.config["REPORTE_MAX_MB"]), estado_http


def _reporte_de_modalidad(modalidad, id_documento):
    d = datos.obtener(id_documento)
    if not d or d["tipo"] != datos_de(modalidad)["tipo"]:
        abort(404)
    return d


@bp.route(BASE)
@roles_required(ESTUDIANTE, *REVISAN)
def lista(modalidad):
    m = datos_de(modalidad)
    if session["rol"] == ESTUDIANTE:
        return _vista_estudiante(modalidad)
    estado = request.args.get("estado")
    estado = estado if estado in ESTADOS else None
    return render_template("reportes_personal.html", modalidad=modalidad, m=m,
                           reportes=datos.listar(m["tipo"], estado), estado_actual=estado, estados=ESTADOS,
                           pendientes=datos.contar_pendientes(m["tipo"]))


@bp.route(BASE + "/subir", methods=["POST"])
@roles_required(ESTUDIANTE)
def subir(modalidad):
    m = datos_de(modalidad)
    asignacion = datos.asignacion_activa_en(_id_estudiante(), m["tipo"])
    if not asignacion:
        flash("Para subir reportes necesitas una postulación aprobada en esta modalidad.", "warning")
        return _vista_estudiante(modalidad, 403)
    errores, contenido = servicio.validar_reporte(request.files.get("archivo"), request.form.get("titulo"))
    if errores:
        registrar_evento("reporte_rechazado_validacion", modalidad=modalidad)
        for e in errores:
            flash(e, "danger")
        return _vista_estudiante(modalidad, 400)
    try:
        ruta = servicio.guardar(contenido, asignacion["id_solicitud"])
        id_doc = datos.insertar(asignacion["id_solicitud"], request.form["titulo"].strip(),
                                servicio.nombre_para_mostrar(request.files["archivo"]), ruta,
                                servicio.tamano_kb(contenido))
    except (mysql.connector.Error, OSError) as e:
        registrar_error("reporte_subir", e)
        flash("No se pudo guardar el reporte. Intenta de nuevo.", "danger")
        return _vista_estudiante(modalidad, 500)
    registrar_evento("reporte_subido", id_documento=id_doc, modalidad=modalidad)
    flash("Reporte enviado. Quedó pendiente de revisión.", "success")
    return redirect(url_for("reportes.lista", modalidad=modalidad))


@bp.route(BASE + "/<int:id_documento>/descargar")
@roles_required(ESTUDIANTE, *REVISAN)
def descargar(modalidad, id_documento):
    d = _reporte_de_modalidad(modalidad, id_documento)
    if session["rol"] == ESTUDIANTE and d["id_estudiante"] != _id_estudiante():
        registrar_evento("acceso_denegado", recurso=f"reporte:{id_documento}")
        abort(403)
    try:
        archivo = servicio.ruta_segura(datos.ruta_de(id_documento) or "")
    except (OSError, TypeError, ValueError) as e:
        registrar_error("reporte_descargar_ruta", e)
        abort(404)
    if not archivo:
        abort(404)
    registrar_evento("reporte_descargado", id_documento=id_documento)
    try:
        respuesta = send_file(archivo, mimetype="application/pdf", as_attachment=True,
                              download_name=d["nombre_archivo"])
    except (OSError, TypeError, ValueError) as e:
        registrar_error("reporte_descargar_archivo", e)
        abort(404)
    respuesta.headers["Cache-Control"] = "private, no-store"
    return respuesta


@bp.route(BASE + "/<int:id_documento>/revision", methods=["POST"])
@roles_required(*REVISAN)
def revision(modalidad, id_documento):
    _reporte_de_modalidad(modalidad, id_documento)
    accion = request.form.get("accion", "")
    observacion = request.form.get("observacion", "").strip()
    if accion not in ("aceptar", "rechazar"):
        flash("Acción no válida.", "warning")
    elif len(observacion) > servicio.OBSERVACION_MAX:
        flash(f"La observación no puede pasar de {servicio.OBSERVACION_MAX} caracteres.", "warning")
    elif accion == "rechazar" and len(observacion) < 5:
        flash("Al rechazar un reporte debes escribir el motivo (al menos 5 caracteres).", "warning")
    else:
        nuevo = "aceptado" if accion == "aceptar" else "rechazado"
        try:
            codigo = datos.revisar(id_documento, nuevo, session["id_usuario"], observacion or None)
        except mysql.connector.Error as e:
            registrar_error("reporte_revisar", e)
            flash("No se pudo guardar la revisión.", "danger")
        else:
            if codigo == "ok":
                registrar_evento("reporte_revisado", id_documento=id_documento, resultado=nuevo)
                flash(f"Reporte {nuevo}.", "success")
            else:
                flash("El reporte ya fue revisado por otra persona.", "warning")
    return redirect(url_for("reportes.lista", modalidad=modalidad))
