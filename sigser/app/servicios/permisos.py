"""Control de acceso (RNF-02, RNF-04).

Cada ruta protegida verifica EN EL SERVIDOR:
  1. que haya sesión iniciada,
  2. que el rol de la sesión esté permitido (si no, 403 sin consultar la base),
  3. que la cuenta siga activa y que el rol vigente en la base siga permitido
     (así, desactivar una cuenta o cambiar su rol surte efecto de inmediato),
  4. que no tenga pendiente el cambio de contraseña temporal.
El control por registro propio (que un estudiante solo vea el suyo) se hace en cada ruta.
"""
from functools import wraps

from flask import abort, flash, redirect, request, session, url_for

from app.datos.usuarios import estado_cuenta

# Roles del sistema (Fase 4). 'asesor' existe en la base pero no se asigna a cuentas.
ADMINISTRADOR = "administrador"          # técnico: cuentas y roles
PERSONAL_ADMIN = "personal_administrativo"
COORDINADOR = "coordinador"
JEFE_CARRERA = "jefe_carrera"
ESTUDIANTE = "estudiante"
EMPRESA = "empresa"

# Rutas permitidas aunque la contraseña temporal siga pendiente
_PERMITIDAS_CON_CAMBIO_PENDIENTE = {"auth.cambiar_password", "auth.logout"}


def _pedir_login():
    flash("Inicia sesión para continuar.", "warning")
    return redirect(url_for("auth.login"))


def _verificar_cuenta():
    """Compara la sesión con la base. Devuelve una respuesta si hay que redirigir, o None."""
    cuenta = estado_cuenta(session["id_usuario"])
    if not cuenta or not cuenta["activo"]:
        session.clear()
        flash("Tu cuenta no está activa.", "warning")
        return redirect(url_for("auth.login"))
    session["rol"] = cuenta["rol"]  # el rol vigente manda sobre el de la sesión
    if cuenta["debe_cambiar_password"] and request.endpoint not in _PERMITIDAS_CON_CAMBIO_PENDIENTE:
        flash("Debes cambiar tu contraseña temporal antes de continuar.", "warning")
        return redirect(url_for("auth.cambiar_password"))
    return None


def login_required(view):
    """Exige una sesión iniciada y una cuenta vigente."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "id_usuario" not in session:
            return _pedir_login()
        respuesta = _verificar_cuenta()
        if respuesta:
            return respuesta
        return view(*args, **kwargs)
    return wrapped


def roles_required(*roles):
    """Restringe una ruta a uno o más roles: @roles_required('coordinador')."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "id_usuario" not in session:
                return _pedir_login()
            if session.get("rol") not in roles:
                abort(403)
            respuesta = _verificar_cuenta()
            if respuesta:
                return respuesta
            if session.get("rol") not in roles:  # el rol cambió en la base
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator
