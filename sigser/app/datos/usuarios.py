"""Consultas de la tabla usuarios (capa de datos). Todas parametrizadas."""
import re

from app.datos.db import execute, query_all, query_one

_NUM_CONTROL_RE = re.compile(r"^\d{8}$")


def buscar_para_login(identificador):
    """Busca por número de control (8 dígitos), correo o nombre de usuario."""
    ident = identificador.strip().lower()
    base = """SELECT u.id_usuario, u.nombre, u.password_hash, u.activo,
                     (u.bloqueado_hasta IS NOT NULL AND u.bloqueado_hasta > NOW()) AS bloqueado,
                     r.nombre AS rol
              FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol """
    if _NUM_CONTROL_RE.match(ident):
        return query_one(base + "JOIN estudiantes e ON e.id_usuario = u.id_usuario "
                                "WHERE e.num_control = %s", (ident,))
    return query_one(base + "WHERE u.correo = %s OR u.nombre_usuario = %s", (ident, ident))


def registrar_fallo(id_usuario, max_intentos, minutos):
    """Suma un intento fallido; al llegar al máximo bloquea la cuenta. True si quedó bloqueada."""
    execute("UPDATE usuarios SET intentos_fallidos = intentos_fallidos + 1 WHERE id_usuario = %s",
            (id_usuario,))
    fila = query_one("SELECT intentos_fallidos FROM usuarios WHERE id_usuario = %s", (id_usuario,))
    if fila and fila["intentos_fallidos"] >= max_intentos:
        execute("""UPDATE usuarios SET intentos_fallidos = 0,
                          bloqueado_hasta = DATE_ADD(NOW(), INTERVAL %s MINUTE)
                   WHERE id_usuario = %s""", (minutos, id_usuario))
        return True
    return False


def registrar_acceso_ok(id_usuario):
    execute("UPDATE usuarios SET intentos_fallidos = 0, bloqueado_hasta = NULL WHERE id_usuario = %s",
            (id_usuario,))


def estado_cuenta(id_usuario):
    """Estado vigente en la base (se consulta en cada petición protegida)."""
    return query_one(
        """SELECT u.activo, u.debe_cambiar_password, r.nombre AS rol
           FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol WHERE u.id_usuario = %s""",
        (id_usuario,))


def obtener(id_usuario):
    return query_one(
        """SELECT u.id_usuario, u.nombre, u.correo, u.nombre_usuario, u.activo, r.nombre AS rol
           FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol WHERE u.id_usuario = %s""",
        (id_usuario,))


def listar():
    return query_all(
        """SELECT u.id_usuario, u.nombre, u.correo, u.nombre_usuario, u.activo,
                  u.debe_cambiar_password, r.nombre AS rol
           FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol ORDER BY u.id_usuario""")


def hash_de(id_usuario):
    fila = query_one("SELECT password_hash FROM usuarios WHERE id_usuario = %s", (id_usuario,))
    return fila["password_hash"] if fila else None


def id_rol_de(nombre):
    fila = query_one("SELECT id_rol FROM roles WHERE nombre = %s", (nombre,))
    return fila["id_rol"] if fila else None


def correo_duplicado(correo, excepto_id=0):
    return bool(query_one("SELECT 1 FROM usuarios WHERE correo = %s AND id_usuario <> %s",
                          (correo, excepto_id)))


def nombre_usuario_duplicado(nombre_usuario, excepto_id=0):
    return bool(query_one("SELECT 1 FROM usuarios WHERE nombre_usuario = %s AND id_usuario <> %s",
                          (nombre_usuario, excepto_id)))


def insertar(id_rol, correo, nombre_usuario, password_hash, nombre):
    """Cuenta nueva: siempre con contraseña temporal (debe cambiarla al entrar)."""
    return execute(
        """INSERT INTO usuarios (id_rol, correo, nombre_usuario, password_hash, nombre,
                                 debe_cambiar_password)
           VALUES (%s, %s, %s, %s, %s, TRUE)""",
        (id_rol, correo, nombre_usuario, password_hash, nombre))


def actualizar(id_usuario, nombre, correo, nombre_usuario, id_rol):
    execute("""UPDATE usuarios SET nombre = %s, correo = %s, nombre_usuario = %s, id_rol = %s
               WHERE id_usuario = %s""", (nombre, correo, nombre_usuario, id_rol, id_usuario))


def cambiar_estado(id_usuario):
    execute("UPDATE usuarios SET activo = NOT activo WHERE id_usuario = %s", (id_usuario,))


def fijar_password(id_usuario, password_hash, debe_cambiar):
    """Guarda una contraseña nueva y levanta cualquier bloqueo por intentos."""
    execute("""UPDATE usuarios SET password_hash = %s, debe_cambiar_password = %s,
                      intentos_fallidos = 0, bloqueado_hasta = NULL
               WHERE id_usuario = %s""", (password_hash, bool(debe_cambiar), id_usuario))
