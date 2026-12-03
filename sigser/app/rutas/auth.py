"""Inicio y cierre de sesión, panel y cambio de contraseña (RF-02, RNF-01, RNF-03)."""
from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, session, url_for)

from app.datos import usuarios as datos
from app.servicios.panel import construir_panel
from app.servicios.permisos import login_required
from app.servicios.registro import registrar_evento
from app.servicios.seguridad import hash_password, verificar_password
from app.servicios.validacion import errores_password

bp = Blueprint("auth", __name__)

MENSAJE_LOGIN = "Usuario o contraseña incorrectos, o la cuenta no está disponible."


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        # El identificador puede ser: número de control (estudiantes), correo o nombre de usuario
        identificador = request.form.get("identificador", "").strip()
        password = request.form.get("password", "")
        if not identificador or not password:
            flash("Completa usuario y contraseña.", "danger")
            return render_template("login.html"), 400

        usuario = datos.buscar_para_login(identificador)
        correcto = verificar_password(password, usuario["password_hash"] if usuario else None)

        if usuario and correcto and usuario["activo"] and not usuario["bloqueado"]:
            datos.registrar_acceso_ok(usuario["id_usuario"])
            session.clear()  # evita fijación de sesión
            session.permanent = True
            session["id_usuario"] = usuario["id_usuario"]
            session["nombre"] = usuario["nombre"]
            session["rol"] = usuario["rol"]
            registrar_evento("login_ok")
            return redirect(url_for("auth.panel"))

        # Solo las cuentas activas y no bloqueadas suman intentos fallidos
        motivo = "credenciales"
        if not usuario:
            motivo = "desconocido"
        elif usuario["bloqueado"]:
            motivo = "bloqueada"
        elif not usuario["activo"]:
            motivo = "inactiva"
        elif not correcto:
            cfg = current_app.config
            if datos.registrar_fallo(usuario["id_usuario"], cfg["LOGIN_MAX_INTENTOS"],
                                     cfg["LOGIN_MINUTOS_BLOQUEO"]):
                motivo = "bloqueo_aplicado"
        # No se registra el texto del identificador: podría ser una contraseña mal escrita
        registrar_evento("login_fallido", motivo=motivo,
                         id_cuenta=usuario["id_usuario"] if usuario else "-")
        flash(MENSAJE_LOGIN, "danger")  # mensaje genérico: no revela si la cuenta existe
        return render_template("login.html"), 401

    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    registrar_evento("logout")
    session.clear()
    return redirect(url_for("auth.login"))


@bp.route("/")
@bp.route("/panel")
@login_required
def panel():
    return render_template("panel.html", **construir_panel(session["rol"], session["id_usuario"]))


@bp.route("/cuenta/password", methods=["GET", "POST"])
@login_required
def cambiar_password():
    """Cambio de contraseña propio. Es obligatorio cuando la actual es temporal."""
    if request.method == "POST":
        actual = request.form.get("actual", "")
        nueva = request.form.get("nueva", "")
        confirmar = request.form.get("confirmar", "")
        errores = []
        if not verificar_password(actual, datos.hash_de(session["id_usuario"])):
            errores.append("La contraseña actual no es correcta.")
        errores.extend(errores_password(nueva))
        if nueva != confirmar:
            errores.append("La confirmación no coincide con la contraseña nueva.")
        if nueva and nueva == actual:
            errores.append("La contraseña nueva debe ser distinta de la actual.")
        if not errores:
            datos.fijar_password(session["id_usuario"], hash_password(nueva), debe_cambiar=False)
            registrar_evento("password_cambiada")
            flash("Contraseña actualizada.", "success")
            return redirect(url_for("auth.panel"))
        registrar_evento("password_cambio_rechazado")
        for m in errores:
            flash(m, "danger")
        return render_template("cambiar_password.html"), 400
    return render_template("cambiar_password.html")
