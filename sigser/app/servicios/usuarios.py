"""Reglas de negocio de cuentas de usuario (RF-02, RF-03)."""
from app.datos import usuarios as datos
from app.servicios.permisos import (ADMINISTRADOR, COORDINADOR, EMPRESA, ESTUDIANTE,
                                    JEFE_CARRERA, PERSONAL_ADMIN)
from app.servicios.validacion import CORREO_RE, NOMBRE_USUARIO_RE, errores_password

# Roles que el administrador técnico puede asignar al crear o editar cuentas.
# 'estudiante' se crea desde el módulo Estudiantes (necesita su ficha académica);
# 'asesor' no se asigna: la Fase 3 exige aprobación antes de darle acceso al sistema.
ROLES_ASIGNABLES = (ADMINISTRADOR, PERSONAL_ADMIN, COORDINADOR, JEFE_CARRERA, EMPRESA)


def puede_gestionar_cuenta(rol_actor, rol_objetivo):
    """Quién puede activar/desactivar y restablecer la contraseña de qué cuentas."""
    if rol_actor == ADMINISTRADOR:
        return True
    if rol_actor == PERSONAL_ADMIN:
        return rol_objetivo == ESTUDIANTE
    return False


def validar_cuenta(datos_form, creando, id_usuario=0):
    """Valida el formulario de alta/edición de una cuenta. Devuelve lista de errores."""
    e = []
    if not datos_form["nombre"] or len(datos_form["nombre"]) > 120:
        e.append("El nombre es obligatorio (máx. 120 caracteres).")
    if not CORREO_RE.match(datos_form["correo"]) or len(datos_form["correo"]) > 120:
        e.append("El correo no es válido.")
    elif datos.correo_duplicado(datos_form["correo"], id_usuario):
        e.append("Ya existe un usuario con ese correo.")
    nombre_usuario = datos_form["nombre_usuario"]
    if nombre_usuario:
        if not NOMBRE_USUARIO_RE.match(nombre_usuario):
            e.append("El nombre de usuario debe empezar con letra y usar solo minúsculas, "
                     "números, punto, guion o guion bajo (3 a 80 caracteres).")
        elif datos.nombre_usuario_duplicado(nombre_usuario, id_usuario):
            e.append("Ya existe un usuario con ese nombre de usuario.")
    if datos_form["rol"] not in ROLES_ASIGNABLES:
        e.append("Selecciona un rol válido.")
    if creando:
        e.extend(errores_password(datos_form.get("password", "")))
    return e
