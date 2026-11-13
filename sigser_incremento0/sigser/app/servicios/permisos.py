"""Decoradores de control de acceso.

OJO: por ahora solo validan el ROL guardado en la sesión. El control por registro
propio (que un usuario solo vea sus expedientes) se agrega a partir del Incremento 1.
"""
from functools import wraps

from flask import abort, flash, redirect, session, url_for


def login_required(view):
    """Exige una sesión iniciada; si no, redirige a /login."""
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
