"""Agente de Actualización de la web.

- Lo que es dato (precios, packs, horario, horarios cerrados, pautas) la web ya lo toma solo de la base.
- Lo que es novedad (una promo, la gift card para las fiestas, un aviso): lo redacta este agente
  y va a la cola de aprobaciones como tipo "web". Con el OK de Antonela se publica en la página.
- Nunca publica solo. Nunca inventa precios ni promesas: si la IA mete un número que Antonela
  no dijo, se usa el texto de ella tal cual.
"""
import re
from datetime import datetime, timedelta

from ..approvals import ColaAprobaciones
from ..cierres import fechas_del_texto
from ..disponibilidad import fecha_linda
from ..llm import LLMError
from ..skills import cargar, normalizar

NOMBRE = "actualizacion_web"
_PEDIDO = re.compile(
    r"^\s*(?:por favor\s*,?\s*)?(?:public[aá](?:lo)?|agreg[aá]|sum[aá]|sub[ií]|pon[eé]|pone)\s+"
    r"(?:una novedad\s+|esto\s+)?(?:en|a)\s+la\s+(?:web|p[aá]gina)\s*(?:que\s+|:\s*|,\s*)?", re.IGNORECASE)
_PEDIDO_NOVEDAD = re.compile(r"^\s*(?:nueva\s+)?novedad(?:\s+para\s+la\s+(?:web|p[aá]gina))?\s*:\s*", re.IGNORECASE)
_ES_PROMO = re.compile(r"(?<![a-z])(promo|promocion|promociones|oferta)(?![a-z])")
_PEDIDO_PROMO = re.compile(
    r"^\s*(?:(?:la|una|nueva)\s+)?(?:promo|promoci[oó]n|oferta)"
    r"(?:\s+(?:de\s+hoy|del\s+d[ií]a|de\s+esta\s+semana|de\s+la\s+semana|para\s+la\s+web))?"
    r"(?:\s+(?:hasta\s+(?:el\s+)?[\wáéíóú/]+(?:\s+de\s+[a-z]+)?|para\s+hoy|para\s+esta\s+semana))?"
    r"\s*(?:es\s*:?|:|,|-)?\s*", re.IGNORECASE)
MIN_LARGO, MAX_LARGO = 8, 400


class ActualizacionWeb:
    def __init__(self, config, llm, almacen, skills_dir=None):
        self.llm, self.almacen = llm, almacen
        self.cola = ColaAprobaciones(almacen)
        self.skill = cargar(NOMBRE, "publicar-novedad", skills_dir)
        self.mensajes = self.skill.textos("Mensajes")
        self.mensajes_promo = cargar(NOMBRE, "publicar-promo", skills_dir).textos("Mensajes")

    def texto_de_la_novedad(self, pedido):
        t = _PEDIDO_NOVEDAD.sub("", _PEDIDO.sub("", pedido or "", count=1), count=1).strip(" .")
        return (t[:1].upper() + t[1:] + ".") if t else ""

    def redactar(self, base):
        if not self.llm.activo:
            return base
        try:
            texto = self.llm.complete(self.skill.cuerpo, base, fallback=base).strip()
        except LLMError:
            return base
        numeros_nuevos = set(re.findall(r"\d+", texto)) - set(re.findall(r"\d+", base))
        if not texto or len(texto) > MAX_LARGO or numeros_nuevos or "$" in texto and "$" not in base:
            return base   # la IA no puede agregar precios, porcentajes ni fechas que Antonela no dijo
        return texto

    # --- promociones (skill publicar-promo) ---

    def es_promo(self, pedido):
        return bool(_ES_PROMO.search(normalizar(pedido or "")))

    def armar_promo(self, pedido, hoy):
        """(texto de la promo, fecha en que vence). Por defecto vale solo por hoy."""
        t = normalizar(re.sub(r"[¿?¡!,;]", " ", pedido or ""))
        fechas = fechas_del_texto(t, hoy)
        if re.search(r"esta semana|toda la semana", t):
            vence = hoy + timedelta(days=6 - hoy.weekday())
        elif fechas:
            vence = fechas[-1]
        else:
            vence = hoy
        texto = _PEDIDO.sub("", pedido or "", count=1)
        texto = _PEDIDO_PROMO.sub("", texto, count=1).strip(" .:,")
        texto = (texto[:1].upper() + texto[1:] + ".") if texto else ""
        return texto, vence

    def atender_promo(self, texto, ahora=None):
        hoy = (ahora or datetime.now()).date()
        base, vence = self.armar_promo(texto, hoy)
        if len(base) < MIN_LARGO:
            return self.mensajes_promo["falta_texto"]
        borrador = self.redactar(base[:MAX_LARGO])
        self.cola.pedir(NOMBRE, borrador, tipo="web", clase="promo", vence=vence.isoformat())
        cuando = self.mensajes_promo["solo_hoy"] if vence == hoy else \
            self.mensajes_promo["hasta"].format(dia=fecha_linda(vence))
        return self.mensajes_promo["preparada"].format(texto=borrador, vence=cuando)

    def atender(self, texto, ahora=None):
        if self.es_promo(texto):
            return self.atender_promo(texto, ahora)
        base = self.texto_de_la_novedad(texto)
        if len(base) < MIN_LARGO:
            return self.mensajes["falta_texto"]
        borrador = self.redactar(base[:MAX_LARGO])
        id_ = self.cola.pedir(NOMBRE, borrador, tipo="web")
        return self.mensajes["preparada"].format(texto=borrador, id=id_)
