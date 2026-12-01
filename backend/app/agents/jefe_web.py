"""Jefe de web (con SEO local): revisa la página y le dice a Antonela qué conviene mejorar.

Todo lo revisa el código, con datos reales (nada inventado):
- que estén los datos que Google usa para mostrarla en Trelew (dominio, perfil de Google Maps, WhatsApp),
- que los servicios tengan precio y duración, y que estén las pautas,
- que la web tenga novedades recientes (Google prefiere páginas vivas) y fotos reales,
- cuántas personas tocaron "Pedí tu turno" en los últimos 7 días.
Corre solo los lunes (tarea automática `jefe_web_semanal`) o cuando Antonela pregunta.
No cambia nada de la web: solo informa. Los cambios los propone Actualización de la web, con aprobación.
"""
from datetime import date, datetime, timedelta

from ..config import ROOT, load_config
from ..disponibilidad import fecha_linda, proximos_dias
from ..skills import cargar

NOMBRE = "jefe_web"
FOTOS = ROOT / "frontend" / "web" / "fotos"
DIAS_NOVEDAD = 30


def clics_turno(almacen, desde):
    return sum(1 for a in almacen.actividad(limite=100000, desde=desde)
               if a["actor"] == "web" and a["accion"] == "clic en pedir turno")


class JefeWeb:
    def __init__(self, config, llm, almacen, skills_dir=None):
        self.almacen = almacen
        self.mensajes = cargar(NOMBRE, "revisar-web", skills_dir).textos("Mensajes")

    def revisar(self, ahora=None):
        ahora = ahora or datetime.now()
        m, mejoras, info = self.mensajes, [], []
        try:
            contacto = load_config(ROOT / "config" / "negocio.json").get("contacto", {})
        except (OSError, ValueError):
            contacto = {}
        if not contacto.get("dominio"):
            mejoras.append(m["sin_dominio"])
        if not contacto.get("google_maps"):
            mejoras.append(m["sin_google_maps"])
        if not contacto.get("whatsapp"):
            mejoras.append(m["sin_whatsapp"])
        if not (FOTOS.exists() and any(FOTOS.glob("*.jp*g"))):
            mejoras.append(m["sin_fotos"])
        for s in self.almacen.servicios():
            if s["precio"] is None:
                mejoras.append(m["sin_precio"].format(servicio=s["nombre"]))
        if not self.almacen.servicios():
            mejoras.append(m["sin_servicios"])
        pautas = self.almacen.pautas()
        for tema, nombre in (("sena", "la seña"), ("cancelacion", "cancelaciones")):
            if tema not in pautas:
                mejoras.append(m["sin_pauta"].format(pauta=nombre))
        novedades = self.almacen.novedades(limite=1)
        hace = ahora - timedelta(days=DIAS_NOVEDAD)
        if not novedades or novedades[0]["publicada"] < hace.isoformat(timespec="seconds"):
            mejoras.append(m["sin_novedades"].format(dias=DIAS_NOVEDAD))

        cerrados = [fecha_linda(date.fromisoformat(d["fecha"])) for d in proximos_dias(self.almacen, ahora.date(), 7)
                    if d["cerrado_por_antonela"]]
        if cerrados:
            info.append(m["cierres"].format(dias=", ".join(cerrados)))
        info.append(m["clics"].format(n=clics_turno(self.almacen, (ahora - timedelta(days=7)).strftime("%Y-%m-%d"))))

        partes = [m["titulo"]]
        partes += ["- " + x for x in mejoras] if mejoras else [m["todo_bien"]]
        partes += info
        return "\n".join(partes)

    def atender(self, texto, ahora=None):
        return self.revisar(ahora)
