from functools import wraps

import bcrypt
from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, session, url_for)

from db import query_all, query_one

bp = Blueprint("auth", __name__)

# Hash ficticio para igualar tiempos cuando el correo no existe
_DUMMY_HASH = bcrypt.hashpw(b"dummy", bcrypt.gensalt())


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "id_usuario" not in session:
            flash("Inicia sesión para continuar.", "warning")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def roles_required(*roles):
    """Restringe una ruta a uno o más roles: @roles_required('coordinador')."""
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if session.get("rol") not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        correo = request.form.get("correo", "").strip().lower()
        password = request.form.get("password", "")

        if not correo or not password:
            flash("Completa correo y contraseña.", "danger")
            return render_template("login.html"), 400

        usuario = query_one(
            """SELECT u.id_usuario, u.nombre, u.password_hash, u.activo, r.nombre AS rol
               FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol
               WHERE u.correo = %s""",
            (correo,),
        )
        hash_ = usuario["password_hash"].encode() if usuario else _DUMMY_HASH
        valido = bcrypt.checkpw(password.encode(), hash_)

        if usuario and valido and usuario["activo"]:
            session.clear()  # evita fijación de sesión
            session.permanent = True
            session["id_usuario"] = usuario["id_usuario"]
            session["nombre"] = usuario["nombre"]
            session["rol"] = usuario["rol"]
            return redirect(url_for("auth.panel"))

        # Mensaje genérico: no revela si el correo existe
        flash("Correo o contraseña incorrectos.", "danger")
        return render_template("login.html"), 401

    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.login"))


@bp.route("/")
@bp.route("/panel")
@login_required
def panel():
    return render_template("panel.html")


@bp.route("/admin/usuarios")
@roles_required("administrador")
def usuarios():
    filas = query_all(
        """SELECT u.id_usuario, u.nombre, u.correo, r.nombre AS rol, u.activo
           FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol
           ORDER BY u.id_usuario"""
    )
    return render_template("usuarios.html", usuarios=filas)
