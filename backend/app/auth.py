"""Login del panel (IT-5): contraseña con bcrypt y token JWT con vencimiento.

- JWT_SECRET (nivel 1, .env) es obligatorio: sin él la API no arranca.
- Un solo rol: admin (Antonela). Todo lo que hace con su token queda a nombre de "antonela".
- Límite de intentos de login por IP.
"""
import os
import threading
import time
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from .storage import ANTONELA

ALGORITMO = "HS256"
MIN_LARGO_SECRETO = 32
MIN_LARGO_CONTRASENA = 10


class AuthError(Exception):
    pass


def secreto_jwt():
    s = os.environ.get("JWT_SECRET", "")
    if len(s) < MIN_LARGO_SECRETO:
        raise AuthError("Falta JWT_SECRET en el .env (mínimo %d caracteres)." % MIN_LARGO_SECRETO)
    return s


def hashear(contrasena):
    if len(contrasena or "") < MIN_LARGO_CONTRASENA:
        raise AuthError("La contraseña tiene que tener al menos %d caracteres." % MIN_LARGO_CONTRASENA)
    return bcrypt.hashpw(contrasena.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def coincide(contrasena, hash_guardado):
    try:
        return bcrypt.checkpw((contrasena or "").encode("utf-8"), hash_guardado.encode("ascii"))
    except (ValueError, AttributeError):
        return False


def crear_token(usuario, rol, secreto, segundos=None):
    segundos = int(segundos or os.environ.get("JWT_EXPIRATION", "3600"))
    vence = datetime.now(timezone.utc) + timedelta(seconds=segundos)
    token = jwt.encode({"sub": usuario, "rol": rol, "exp": vence}, secreto, algorithm=ALGORITMO)
    return token, vence


def leer_token(token, secreto):
    """Devuelve el actor ('antonela' si es admin). Si el token no sirve, AuthError."""
    try:
        datos = jwt.decode(token, secreto, algorithms=[ALGORITMO], options={"require": ["exp", "sub"]})
    except jwt.PyJWTError:
        raise AuthError("Token inválido o vencido.")
    if datos.get("rol") != "admin":
        raise AuthError("Sin permiso.")
    return ANTONELA


class LimiteIntentos:
    """Máximo `maximo` intentos fallidos por IP cada `ventana` segundos."""

    def __init__(self, maximo=5, ventana=60):
        self.maximo, self.ventana = maximo, ventana
        self.fallos = {}
        self.candado = threading.Lock()

    def bloqueado(self, ip):
        with self.candado:
            ahora = time.monotonic()
            self.fallos[ip] = [t for t in self.fallos.get(ip, []) if ahora - t < self.ventana]
            return len(self.fallos[ip]) >= self.maximo

    def fallo(self, ip):
        with self.candado:
            self.fallos.setdefault(ip, []).append(time.monotonic())

    def limpiar(self, ip):
        with self.candado:
            self.fallos.pop(ip, None)
