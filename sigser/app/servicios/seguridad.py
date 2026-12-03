"""Utilidades de seguridad: hash y verificación de contraseñas con bcrypt."""
import bcrypt

# bcrypt solo usa los primeros 72 bytes de la contraseña; por eso se valida ese máximo al crearlas
_HASH_FICTICIO = bcrypt.hashpw(b"dummy", bcrypt.gensalt())


def hash_password(password):
    """Devuelve el hash bcrypt (texto) de una contraseña. Nunca se guarda la contraseña en claro."""
    return bcrypt.hashpw(password.encode()[:72], bcrypt.gensalt()).decode()


def verificar_password(password, hash_guardado):
    """True si la contraseña coincide. Si no hay hash (usuario inexistente) compara contra un
    hash ficticio para tardar lo mismo y no revelar si la cuenta existe."""
    objetivo = hash_guardado.encode() if hash_guardado else _HASH_FICTICIO
    coincide = bcrypt.checkpw(password.encode()[:72], objetivo)
    return coincide and hash_guardado is not None
