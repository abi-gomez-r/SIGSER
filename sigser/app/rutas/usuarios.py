"""Gestión de cuentas por el administrador técnico (RF-03)."""
import mysql.connector
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from app.datos import usuarios as datos
from app.servicios.permisos import ADMINISTRADOR, ESTUDIANTE, roles_required
from app.servicios.registro import registrar_error, registrar_evento
from app.servicios.seguridad import hash_password
from app.servicios.usuarios import ROLES_ASIGNABLES, validar_cuenta
from app.servicios.validacion import errores_password, limpio

bp = Blueprint("usuarios", __name__, url_prefix="/admin/usuarios")
CAMPOS = ("nombre", "correo", "nombre_usuario", "rol")


def _leer_form():
    d = {c: limpio(request.form, c) for c in CAMPOS}
    d["correo"] = d["correo"].lower()
    d["nombre_usuario"] = d["nombre_usuario"].lower()
    return d


def _obtener_o_404(id_usuario):
    cuenta = datos.obtener(id_usuario)
    if not cuenta:
        abort(404)
    return cuenta


@bp.route("")
@roles_required(ADMINISTRADOR)
def lista():
    return render_template("usuarios.html", usuarios=datos.listar(),
                           estudiante=ESTUDIANTE, asignables=ROLES_ASIGNABLES)


@bp.route("/nuevo", methods=["GET", "POST"])
@roles_required(ADMINISTRADOR)
def nuevo():
    form = {c: "" for c in CAMPOS}
    if request.method == "POST":
        form = _leer_form()
        form["password"] = request.form.get("password", "")
        errores = validar_cuenta(form, creando=True)
        if not errores:
            try:
                id_nuevo = datos.insertar(datos.id_rol_de(form["rol"]), form["correo"],
                                          form["nombre_usuario"] or None,
                                          hash_password(form["password"]), form["nombre"])
                registrar_evento("cuenta_creada", id_cuenta=id_nuevo, rol=form["rol"])
                flash("Cuenta creada. Deberá cambiar la contraseña temporal al entrar.", "success")
                return redirect(url_for("usuarios.lista"))
            except mysql.connector.Error as e:
                registrar_error("cuenta_crear", e)
                errores.append("No se pudo guardar la cuenta. Intenta de nuevo.")
        for m in errores:
            flash(m, "danger")
        form.pop("password", None)
        return render_template("usuarios_form.html", datos=form, creando=True,
                               roles=ROLES_ASIGNABLES), 400
    return render_template("usuarios_form.html", datos=form, creando=True, roles=ROLES_ASIGNABLES)


@bp.route("/<int:id_usuario>/editar", methods=["GET", "POST"])
@roles_required(ADMINISTRADOR)
def editar(id_usuario):
    cuenta = _obtener_o_404(id_usuario)
    # Las fichas de estudiantes las edita el personal administrativo; 'asesor' no se asigna
    if cuenta["rol"] not in ROLES_ASIGNABLES:
        abort(403)
    es_propia = cuenta["id_usuario"] == session["id_usuario"]
    if request.method == "POST":
        form = _leer_form()
        if es_propia:
            form["rol"] = cuenta["rol"]  # nadie puede cambiarse su propio rol
        errores = validar_cuenta(form, creando=False, id_usuario=id_usuario)
        if not errores:
            try:
                datos.actualizar(id_usuario, form["nombre"], form["correo"],
                                 form["nombre_usuario"] or None, datos.id_rol_de(form["rol"]))
                registrar_evento("cuenta_editada", id_cuenta=id_usuario, rol=form["rol"])
                flash("Cuenta actualizada.", "success")
                return redirect(url_for("usuarios.lista"))
            except mysql.connector.Error as e:
                registrar_error("cuenta_editar", e)
                errores.append("No se pudo actualizar la cuenta.")
        for m in errores:
            flash(m, "danger")
        return render_template("usuarios_form.html", datos=form, creando=False,
                               roles=ROLES_ASIGNABLES, id_usuario=id_usuario,
                               rol_bloqueado=es_propia), 400
    form = {c: (cuenta[c] or "") for c in CAMPOS}
    return render_template("usuarios_form.html", datos=form, creando=False,
                           roles=ROLES_ASIGNABLES, id_usuario=id_usuario, rol_bloqueado=es_propia)


@bp.route("/<int:id_usuario>/estado", methods=["POST"])
@roles_required(ADMINISTRADOR)
def estado(id_usuario):
    _obtener_o_404(id_usuario)
    if id_usuario == session["id_usuario"]:
        flash("No puedes desactivar tu propia cuenta.", "warning")
        return redirect(url_for("usuarios.lista"))
    datos.cambiar_estado(id_usuario)
    registrar_evento("cuenta_estado_cambiado", id_cuenta=id_usuario)
    flash("Estado de la cuenta actualizado.", "success")
    return redirect(url_for("usuarios.lista"))


@bp.route("/<int:id_usuario>/password", methods=["GET", "POST"])
@roles_required(ADMINISTRADOR)
def restablecer_password(id_usuario):
    """Asigna una contraseña temporal; la persona debe cambiarla al entrar."""
    cuenta = _obtener_o_404(id_usuario)
    if id_usuario == session["id_usuario"]:
        flash("Para tu propia contraseña usa 'Cambiar contraseña'.", "warning")
        return redirect(url_for("usuarios.lista"))
    if request.method == "POST":
        errores = errores_password(request.form.get("password", ""))
        if not errores:
            datos.fijar_password(id_usuario, hash_password(request.form["password"]),
                                 debe_cambiar=True)
            registrar_evento("password_restablecida", id_cuenta=id_usuario)
            flash("Contraseña temporal asignada. Deberá cambiarla al entrar.", "success")
            return redirect(url_for("usuarios.lista"))
        for m in errores:
            flash(m, "danger")
        return render_template("restablecer_password.html", cuenta=cuenta,
                               cancelar=url_for("usuarios.lista")), 400
    return render_template("restablecer_password.html", cuenta=cuenta,
                           cancelar=url_for("usuarios.lista"))
