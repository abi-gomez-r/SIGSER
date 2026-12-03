import re

CORREO_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TELEFONO_RE = re.compile(r"^[0-9+()\- ]{7,20}$")
RFC_RE = re.compile(r"^[A-ZÑ&]{3,4}[0-9]{6}[A-Z0-9]{3}$")


def limpio(form, campo):
    return form.get(campo, "").strip()


# --- Usuarios y contraseñas (Incremento 1) ---
# Nombre de usuario: empieza con letra, minúsculas, números . _ -  (así nunca se confunde
# con un número de control de 8 dígitos ni con un correo)
NOMBRE_USUARIO_RE = re.compile(r"^[a-z][a-z0-9._-]{2,79}$")
PASSWORD_MIN = 8
PASSWORD_MAX_BYTES = 72  # límite real de bcrypt


def errores_password(password):
    """Reglas de contraseña. Devuelve una lista de mensajes (vacía si es válida)."""
    errores = []
    if len(password) < PASSWORD_MIN:
        errores.append(f"La contraseña debe tener al menos {PASSWORD_MIN} caracteres.")
    if len(password.encode()) > PASSWORD_MAX_BYTES:
        errores.append("La contraseña es demasiado larga (máximo 72 bytes).")
    return errores
