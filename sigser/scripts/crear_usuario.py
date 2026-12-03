"""Crea una cuenta de personal (administrador, personal_administrativo, coordinador,
jefe_carrera o empresa) con contraseña hasheada. Pide la contraseña en pantalla.

Uso: python scripts/crear_usuario.py correo@dominio.mx "Nombre Completo" administrador [nombre_usuario]

Los estudiantes se registran desde el módulo Estudiantes del sistema (necesitan su ficha académica).
El rol 'asesor' no se asigna: la Fase 3 exige aprobación antes de darle acceso al sistema.
"""
import getpass
import sys
from pathlib import Path

import mysql.connector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import Config  # noqa: E402
from app.servicios.seguridad import hash_password  # noqa: E402
from app.servicios.usuarios import ROLES_ASIGNABLES  # noqa: E402
from app.servicios.validacion import CORREO_RE, NOMBRE_USUARIO_RE, errores_password  # noqa: E402


def main():
    if len(sys.argv) not in (4, 5):
        sys.exit(__doc__)
    correo, nombre, rol = sys.argv[1].strip().lower(), sys.argv[2].strip(), sys.argv[3].strip()
    nombre_usuario = sys.argv[4].strip().lower() if len(sys.argv) == 5 else None
    if not CORREO_RE.match(correo):
        sys.exit("El correo no es válido.")
    if rol not in ROLES_ASIGNABLES:
        sys.exit(f"Rol no permitido: {rol}. Roles disponibles: {', '.join(ROLES_ASIGNABLES)}")
    if nombre_usuario and not NOMBRE_USUARIO_RE.match(nombre_usuario):
        sys.exit("Nombre de usuario no válido (minúsculas, números, . _ -; debe empezar con letra).")
    password = getpass.getpass("Contraseña (mín. 8 caracteres): ")
    problemas = errores_password(password)
    if problemas:
        sys.exit(" ".join(problemas))

    db = mysql.connector.connect(**Config.DB_CONFIG)
    cur = db.cursor()
    cur.execute("SELECT id_rol FROM roles WHERE nombre = %s", (rol,))
    fila = cur.fetchone()
    if not fila:
        sys.exit(f"El rol {rol} no existe en la base. Aplica las migraciones: python scripts/migrar.py --aplicar")
    cur.execute("SELECT 1 FROM usuarios WHERE correo = %s OR (nombre_usuario IS NOT NULL AND nombre_usuario = %s)",
                (correo, nombre_usuario))
    if cur.fetchone():
        sys.exit("Ya existe una cuenta con ese correo o nombre de usuario.")
    cur.execute(
        "INSERT INTO usuarios (id_rol, correo, nombre_usuario, password_hash, nombre) VALUES (%s,%s,%s,%s,%s)",
        (fila[0], correo, nombre_usuario, hash_password(password), nombre),
    )
    db.commit()
    print(f"Usuario {correo} creado con rol {rol}.")


if __name__ == "__main__":
    main()
