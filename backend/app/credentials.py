"""Claves de nivel 3 guardadas cifradas en la base (IT-6, Regla 4).

- Se cifran con ENCRYPTION_KEY (nivel 1, .env), con Fernet (biblioteca `cryptography`).
- El panel solo dice si una clave está "cargada" o "falta": nunca devuelve el valor.
- Solo se aceptan los nombres de la lista (no se guarda cualquier cosa).
"""
import base64
import hashlib
import os

from cryptography.fernet import Fernet, InvalidToken

NOMBRES = ("LLM_API_KEY", "SUPABASE_URL", "SUPABASE_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID",
           "WHATSAPP_TOKEN", "WHATSAPP_PHONE_ID", "WHATSAPP_VERIFY_TOKEN",
           "MP_ACCESS_TOKEN_PRUEBA", "MP_ACCESS_TOKEN", "MP_WEBHOOK_SECRET",
           "VOZ_API_KEY")
MAX_LARGO = 4000


class CredencialError(Exception):
    pass


def nueva_clave():
    """Para generar ENCRYPTION_KEY la primera vez (python -m app.cli generar-claves)."""
    return Fernet.generate_key().decode("ascii")


class Credenciales:
    def __init__(self, almacen, clave=None):
        clave = clave if clave is not None else os.environ.get("ENCRYPTION_KEY", "")
        try:
            self.fernet = Fernet(clave.encode("ascii") if isinstance(clave, str) else clave)
        except (ValueError, TypeError):
            # Servidores que generan la clave solos (Render) no la dan en formato Fernet:
            # si es larga y al azar, se deriva una clave Fernet de ella.
            if isinstance(clave, str) and len(clave) >= 32:
                self.fernet = Fernet(base64.urlsafe_b64encode(hashlib.sha256(clave.encode("utf-8")).digest()))
            else:
                raise CredencialError("Falta ENCRYPTION_KEY en el .env o no es válida.")
        self.almacen = almacen

    def guardar(self, nombre, valor, actor):
        if nombre not in NOMBRES:
            raise CredencialError("Esa clave no está en la lista.")
        valor = (valor or "").strip()
        if not valor or len(valor) > MAX_LARGO:
            raise CredencialError("El valor está vacío o es demasiado largo.")
        self.almacen.guardar_credencial(nombre, self.fernet.encrypt(valor.encode("utf-8")).decode("ascii"), actor)
        self.almacen.registrar_actividad(actor, "cargó una clave", nombre)

    def leer(self, nombre):
        """Para uso interno de los agentes (nunca para mostrar en el panel)."""
        cifrada = self.almacen.credencial_cifrada(nombre)
        if cifrada is None:
            return None
        try:
            return self.fernet.decrypt(cifrada.encode("ascii")).decode("utf-8")
        except InvalidToken:
            raise CredencialError("No pude leer la clave %s (¿cambió ENCRYPTION_KEY?)." % nombre)

    def estado(self):
        cargadas = self.almacen.credenciales_cargadas()
        return [{"nombre": n, "cargada": n in cargadas, "actualizada": cargadas.get(n)} for n in NOMBRES]
