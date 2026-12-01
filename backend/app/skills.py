"""Lee las skills de cada agente (skills/<agente>/<skill>.md).

Las skills son el manual de cada agente. El código saca de ahí las palabras clave
y los mensajes, así Antonela (o Guada) puede cambiar el comportamiento editando un markdown.
"""
import re
import unicodedata
from pathlib import Path

from .config import ROOT

SKILLS_DIR = ROOT / "skills"
_ITEM = re.compile(r"^\s*-\s*([\w-]+)\s*:\s*(.+?)\s*$")


def normalizar(texto):
    """Minúsculas, sin acentos y con espacios simples: así 'Señas' y 'senas' son iguales."""
    t = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode("ascii")
    return " ".join(t.lower().split())


def buscar(texto, palabras):
    """Devuelve las palabras clave que aparecen en el texto (al principio de una palabra)."""
    t = normalizar(re.sub(r"[¿?¡!.,;:]", " ", texto or ""))
    encontradas = []
    for p in palabras:
        if re.search(r"(?<![a-z0-9])" + re.escape(normalizar(p)), t):
            encontradas.append(p)
    return encontradas


def _frontmatter(raw):
    if raw.startswith("---"):
        partes = raw.split("---", 2)
        if len(partes) == 3:
            meta = {}
            for linea in partes[1].splitlines():
                if ":" in linea:
                    k, v = linea.split(":", 1)
                    meta[k.strip()] = v.strip()
            return meta, partes[2]
    return {}, raw


class Skill:
    def __init__(self, path):
        raw = Path(path).read_text(encoding="utf-8")
        self.meta, self.cuerpo = _frontmatter(raw)
        self.nombre = self.meta.get("name", Path(path).stem)

    def textos(self, seccion):
        """Las líneas '- clave: texto' debajo de '## <seccion>', en orden."""
        resultado, dentro = {}, False
        for linea in self.cuerpo.splitlines():
            if linea.startswith("## "):
                dentro = normalizar(linea[3:]) == normalizar(seccion)
                continue
            if dentro:
                m = _ITEM.match(linea)
                if m:
                    resultado[m.group(1)] = m.group(2)
        return resultado

    def lista(self, seccion):
        """Como textos(), pero cada valor partido por comas: {'clave': ['a', 'b']}."""
        return {k: [x.strip() for x in v.split(",") if x.strip()]
                for k, v in self.textos(seccion).items()}


def cargar(agente, nombre, base=None):
    base = Path(base) if base else SKILLS_DIR
    return Skill(base / agente / (nombre + ".md"))
