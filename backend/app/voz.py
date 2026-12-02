"""Adaptador único de voz a texto (Regla 9): el micrófono del chat del panel.

- Ninguna otra parte sabe qué proveedor se usa: todos llaman a Voz.a_texto().
- Proveedor, modelo e idioma viven en config/voz.json. La llave es nivel 3 (Más → Claves, cifrada).
- El audio se pasa a texto y se descarta: no se guarda ni se escribe en ningún registro.
- Solo para que Antonela le hable a su Orquestador. Nunca audios de clientas.
"""
import json
import time
from collections import deque

import httpx

from .config import ROOT

TIPOS = ("audio/webm", "audio/ogg", "audio/mp4", "audio/aac", "audio/mpeg", "audio/wav", "audio/x-m4a")
EXTENSION = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/aac": "aac",
             "audio/mpeg": "mp3", "audio/wav": "wav", "audio/x-m4a": "m4a"}
MAX_TEXTO = 1000  # lo mismo que acepta el chat


class VozError(Exception):
    """El proveedor no respondió o respondió mal (sin detalles: pueden traer datos)."""


class AudioNoValido(Exception):
    pass


class SinLlave(Exception):
    pass


class MuchosAudios(Exception):
    pass


def cargar_voz(path=None):
    with open(path or ROOT / "config" / "voz.json", encoding="utf-8") as f:
        return json.load(f)


def tipo_limpio(content_type):
    """'audio/webm;codecs=opus' → 'audio/webm'."""
    return (content_type or "").split(";")[0].strip().lower()


class ElevenLabs:
    """Speech to Text de ElevenLabs (POST /v1/speech-to-text). En las pruebas se reemplaza por uno simulado."""

    def __init__(self, llave, cfg):
        self.llave, self.cfg = llave, cfg

    def transcribir(self, audio, tipo, idioma):
        archivo = ("audio." + EXTENSION.get(tipo, "webm"), audio, tipo)
        datos = {"model_id": self.cfg["modelo"], "tag_audio_events": "false"}
        if idioma:
            datos["language_code"] = idioma
        try:
            r = httpx.post(self.cfg["url"], headers={"xi-api-key": self.llave}, data=datos,
                           files={"file": archivo}, timeout=self.cfg.get("segundos_espera", 30))
        except httpx.HTTPError:
            raise VozError("sin respuesta")
        if r.status_code >= 300:
            raise VozError("respuesta %d" % r.status_code)
        try:
            return r.json().get("text") or ""
        except ValueError:
            raise VozError("respuesta rara")


PROVEEDORES = {"elevenlabs": ElevenLabs}


class Voz:
    def __init__(self, cfg, leer_llave, proveedores=None):
        """`leer_llave(nombre)` devuelve la llave guardada (o None). `proveedores` se cambia en las pruebas."""
        self.cfg = cfg
        self.leer_llave = leer_llave
        self.proveedores = proveedores or PROVEEDORES
        self.usos = deque()

    def conectada(self):
        return self.cfg.get("proveedor") in self.proveedores and bool(self.leer_llave(self.cfg["llave"]))

    def estado(self):
        return {"conectada": self.conectada(), "max_segundos": self.cfg.get("max_segundos", 60),
                "max_bytes": self.cfg.get("max_bytes", 2000000)}

    def revisar(self, audio, content_type):
        tipo = tipo_limpio(content_type)
        if tipo not in TIPOS:
            raise AudioNoValido("Ese tipo de audio no lo puedo leer.")
        if len(audio) < self.cfg.get("min_bytes", 1000):
            raise AudioNoValido("El audio es muy cortito. Mantené un poco más y hablá cerca del celu.")
        if len(audio) > self.cfg.get("max_bytes", 2000000):
            raise AudioNoValido("El audio es muy largo. Probá con un mensaje de menos de un minuto.")
        return tipo

    def _contar(self):
        """Tope de audios por hora, para que un error no gaste la cuenta de ElevenLabs."""
        ahora = time.monotonic()
        while self.usos and ahora - self.usos[0] > 3600:
            self.usos.popleft()
        if len(self.usos) >= self.cfg.get("por_hora", 60):
            raise MuchosAudios()
        self.usos.append(ahora)

    def a_texto(self, audio, content_type):
        tipo = self.revisar(audio, content_type)
        nombre = self.cfg.get("proveedor")
        if nombre not in self.proveedores:
            raise SinLlave()
        llave = self.leer_llave(self.cfg["llave"])
        if not llave:
            raise SinLlave()
        self._contar()
        cliente = self.proveedores[nombre](llave, self.cfg["proveedores"].get(nombre, {}))
        texto = cliente.transcribir(audio, tipo, self.cfg.get("idioma"))
        return " ".join(texto.split())[:MAX_TEXTO]
