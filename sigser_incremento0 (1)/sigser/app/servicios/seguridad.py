"""Utilidades de seguridad: hash de contraseñas con bcrypt."""
import bcrypt


def hash_password(password):
    """Devuelve el hash bcrypt (texto) de una contraseña. Nunca se guarda la contraseña en claro."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
