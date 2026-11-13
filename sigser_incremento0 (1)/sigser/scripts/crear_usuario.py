"""Crea un usuario con contraseña hasheada.
Uso: python scripts/crear_usuario.py correo@dominio.mx "Nombre Completo" administrador
"""
import getpass
import sys
from pathlib import Path

import bcrypt
import mysql.connector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.config import Config  # noqa: E402


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    correo, nombre, rol = sys.argv[1].lower(), sys.argv[2], sys.argv[3]
    password = getpass.getpass("Contraseña (mín. 8 caracteres): ")
    if len(password) < 8:
        sys.exit("La contraseña es demasiado corta.")
    hash_ = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    db = mysql.connector.connect(**Config.DB_CONFIG)
    cur = db.cursor()
    cur.execute("SELECT id_rol FROM roles WHERE nombre = %s", (rol,))
    fila = cur.fetchone()
    if not fila:
        sys.exit(f"Rol inexistente: {rol}")
    cur.execute(
        "INSERT INTO usuarios (id_rol, correo, password_hash, nombre) VALUES (%s,%s,%s,%s)",
        (fila[0], correo, hash_, nombre),
    )
    db.commit()
    print(f"Usuario {correo} creado con rol {rol}.")


if __name__ == "__main__":
    main()
