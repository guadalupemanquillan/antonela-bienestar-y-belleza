"""Equipo de contenido para Instagram (UJ-7, Día 13 del curso, adaptado a Antonela).

Cuatro roles que comparten un tablero (la tabla piezas_contenido) y la cola de aprobaciones:
- Radar: elige el tema del día del banco de piezas (sale del folleto). Lo decide el código: formato del día,
  temporada, molde distinto al anterior y lo que hace más tiempo que no sale. Todavía no mira cuentas de afuera.
- Guionista: sin IA usa la pieza del banco tal cual; con IA escribe una versión nueva sobre el mismo tema.
- Editora: revisa con código (números nuevos, precios, palabras prohibidas, señales de IA, largos y formato).
  Devuelve hasta 2 veces; si no pasa, se usa la pieza del banco y se avisa.
- Diseñadora: arma la guía para Canva (carrusel) o para grabar (reel) con la marca.
Todo va a Aprobar como tipo "instagram". Aprobar NO publica nada: Antonela lo copia y lo sube ella.
Nunca se agregan precios, números, casos ni resultados que no estén en el banco.
"""
import json
import re
from datetime import datetime

from ..approvals import ColaAprobaciones
from ..disponibilidad import fecha_linda
from ..llm import LLMError
from ..skills import buscar, cargar, normalizar

NOMBRE = "contenido"
DIAS = ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo")
FORMATOS = ("carrusel", "reel")
POSTEO, PLACAS, GUION = "TEXTO DEL POSTEO", "PLACAS PARA CANVA", "GUION PARA GRABAR"
_CLAVE = re.compile(r"^\s*-\s*([\w-]+)\s*:\s*(.+?)\s*$")
_EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
_VINETA = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s", re.MULTILINE)
_PIDE_REEL = ("reel", "reels", "video")
_PIDE_CARRUSEL = ("carrusel", "carrousel", "placas")


def contar_palabras(texto):
    return len(re.findall(r"\w+", texto or ""))


def leer_banco(cuerpo):
    """Las piezas de banco-de-piezas.md: [{tema, titulo, pilar, molde, formato, meses, palabras, por_que,
    posteo, placas: [{titulo, texto}], guion}]."""
    piezas, actual, seccion = [], None, None
    for linea in cuerpo.splitlines():
        if linea.startswith("## pieza:"):
            actual = {"tema": linea.split(":", 1)[1].strip(), "posteo": [], "placas": [], "guion": []}
            piezas.append(actual)
            seccion = None
            continue
        if actual is None:
            continue
        if linea.startswith("### "):
            seccion = normalizar(linea[4:])
            continue
        if seccion is None:
            m = _CLAVE.match(linea)
            if m:
                actual[m.group(1)] = m.group(2)
        elif seccion == "posteo":
            actual["posteo"].append(linea)
        elif seccion == "guion":
            actual["guion"].append(linea)
        elif seccion == "placas" and linea.strip().startswith("- "):
            titulo, _, texto = linea.strip()[2:].partition("|")
            actual["placas"].append({"titulo": titulo.strip(), "texto": texto.strip()})
    for p in piezas:
        p["posteo"] = "\n".join(p["posteo"]).strip()
        p["guion"] = "\n".join(p["guion"]).strip()
        p["formato"] = normalizar(p.get("formato", ""))
        meses = normalizar(p.get("meses", "todos"))
        p["meses"] = None if meses in ("", "todos") else {int(x) for x in re.findall(r"\d+", meses)}
        p["palabras"] = [x.strip() for x in p.get("palabras", "").split(",") if x.strip()]
        for k in ("titulo", "pilar", "molde", "por_que"):
            p.setdefault(k, "")
    return [p for p in piezas if p["formato"] in FORMATOS]


def texto_de(pieza):
    """Todo lo que la clienta va a leer o escuchar de la pieza (para revisarlo)."""
    placas = " ".join(x["titulo"] + " " + x["texto"] for x in pieza.get("placas") or [])
    return " ".join([pieza.get("posteo") or "", placas, pieza.get("guion") or ""])


class Editora:
    """Rol 3: revisa. Nunca reescribe: devuelve la lista de faltas (vacía = aprobada)."""

    def __init__(self, skill, estrategia):
        self.m = skill.textos("Mensajes")
        self.lim = {k: int(v) for k, v in skill.textos("Límites").items()}
        self.senales = skill.lista("Señales de texto de IA").get("senales", [])
        self.prohibidas = estrategia.lista("Palabras prohibidas").get("prohibidas", [])

    def revisar(self, pieza, base):
        m, lim, faltas = self.m, self.lim, []
        formato = base["formato"]
        if not pieza or not (pieza.get("posteo") or "").strip() or \
                (formato == "carrusel" and not pieza.get("placas")) or (formato == "reel" and not (pieza.get("guion") or "").strip()):
            return [m["vacio"]]
        todo = texto_de(pieza)
        nuevos = set(re.findall(r"\d+", todo)) - set(re.findall(r"\d+", texto_de(base)))
        if nuevos:
            faltas.append(m["numero"].format(numeros=", ".join(sorted(nuevos))))
        if "$" in todo or "%" in todo:
            faltas.append(m["plata"])
        malas = buscar(todo, self.prohibidas)
        if malas:
            faltas.append(m["prohibida"].format(palabras=", ".join(malas)))
        senales = buscar(todo, self.senales)
        if len(senales) >= 3:
            faltas.append(m["senales"].format(senales=", ".join(senales)))
        n = contar_palabras(pieza["posteo"])
        if not lim["posteo_min"] <= n <= lim["posteo_max"]:
            faltas.append(m["posteo_largo"].format(n=n, min=lim["posteo_min"], max=lim["posteo_max"]))
        if formato == "carrusel":
            placas = pieza["placas"]
            if not lim["placas_min"] <= len(placas) <= lim["placas_max"]:
                faltas.append(m["placas_cantidad"].format(n=len(placas), min=lim["placas_min"], max=lim["placas_max"]))
            n = contar_palabras(placas[0]["titulo"])
            if n > lim["portada_max"]:
                faltas.append(m["portada"].format(n=n, max=lim["portada_max"]))
            for i, x in enumerate(placas, 1):
                n = contar_palabras(x["titulo"] + " " + x["texto"])
                if n > lim["placa_max"]:
                    faltas.append(m["placa_larga"].format(i=i, n=n, max=lim["placa_max"]))
            forma = "\n".join(x["titulo"] + "\n" + x["texto"] for x in placas)
        else:
            n = contar_palabras(pieza["guion"])
            if not lim["guion_min"] <= n <= lim["guion_max"]:
                faltas.append(m["guion_largo"].format(n=n, min=lim["guion_min"], max=lim["guion_max"]))
            forma = pieza["guion"]
        if _VINETA.search(forma) or any(c in forma for c in "[]#") or _EMOJI.search(forma):
            faltas.append(m["formato"])
        return faltas


class Contenido:
    def __init__(self, config, llm, almacen, skills_dir=None):
        self.llm, self.almacen = llm, almacen
        self.cola = ColaAprobaciones(almacen)
        sk = lambda nombre: cargar(NOMBRE, nombre, skills_dir)
        self.estrategia, self.guionista, self.criterio = sk("estrategia"), sk("guionista"), sk("criterio")
        self.editora = Editora(sk("editora"), self.estrategia)
        radar = sk("radar")
        self.formato_dia = {normalizar(k): normalizar(v) for k, v in radar.textos("Formato por día").items()}
        reglas = radar.textos("Reglas")
        self.sin_repetir = int(reglas.get("sin_repetir", 5))
        self.tope = int(reglas.get("tope_esperando", 6))
        self.cierre = self.estrategia.textos("Cierre")
        dis = sk("disenadora")
        self.guia = {"carrusel": dis.textos("Guía para carrusel"), "reel": dis.textos("Guía para reel")}
        self.fotos = dis.textos("Fotos de Antonela")
        dia = sk("contenido-del-dia")
        self.mensajes = dia.textos("Mensajes")
        self.frases_otra = dia.lista("Para pedir otra").get("otra", [])
        # Solo entran al banco las piezas que pasan la revisión de la Editora.
        self.banco = [p for p in leer_banco(sk("banco-de-piezas").cuerpo) if not self.editora.revisar(p, p)]

    # --- Radar: elige el tema ---

    def elegir(self, pedido, hoy):
        historial = self.almacen.piezas(limite=60)
        hoy_iso = hoy.isoformat()
        de_hoy = {h["tema"] for h in historial if h["fecha"] == hoy_iso}
        recientes = {h["tema"] for h in historial[:self.sin_repetir]}
        en_temporada = [p for p in self.banco if p["meses"] is None or hoy.month in p["meses"]]
        puntual = [p for p in en_temporada if pedido and buscar(pedido, p["palabras"])]
        if puntual:
            candidatos = [p for p in puntual if p["tema"] not in de_hoy] or puntual
        else:
            candidatos = [p for p in en_temporada if p["tema"] not in recientes | de_hoy] or \
                [p for p in en_temporada if p["tema"] not in de_hoy]
        pide = "reel" if buscar(pedido, _PIDE_REEL) else "carrusel" if buscar(pedido, _PIDE_CARRUSEL) else None
        if pide:
            candidatos = [p for p in candidatos if p["formato"] == pide] or candidatos
        if not candidatos:
            return None
        formato = pide or self.formato_dia.get(DIAS[hoy.weekday()], "carrusel")
        ultimo_molde = historial[0]["molde"] if historial else None
        uso = {}
        for i, h in enumerate(historial):
            uso.setdefault(h["tema"], i)
        orden = {p["tema"]: i for i, p in enumerate(self.banco)}
        return min(candidatos, key=lambda p: (p["formato"] != formato, p["meses"] is None,
                                              p["molde"] == ultimo_molde, -uso.get(p["tema"], 10 ** 6),
                                              orden[p["tema"]]))

    # --- Guionista (con la Editora al lado) ---

    def escribir(self, base):
        """(pieza, origen, uso_la_base_porque_la_ia_no_paso)."""
        if not self.llm.activo:
            return base, "banco", False
        sistema = "\n\n".join([self.guionista.cuerpo, self.estrategia.cuerpo, self.criterio.cuerpo])
        faltas = []
        for vuelta in range(3):   # la primera versión + hasta 2 vueltas de la Editora
            pedido = {"tema": base["titulo"], "pilar": base["pilar"], "molde": base["molde"],
                      "formato": base["formato"], "pieza_base": {k: base[k] for k in ("posteo", "placas", "guion")}}
            if faltas:
                pedido["la_editora_te_devolvio_esto"] = faltas
            try:
                crudo = self.llm.complete(sistema, json.dumps(pedido, ensure_ascii=False), fallback="")
            except LLMError:
                return base, "banco", True
            pieza = self._leer(crudo, base)
            faltas = self.editora.revisar(pieza, base)
            if not faltas:
                return pieza, "ia", False
            self.almacen.registrar_actividad(NOMBRE, "la editora devolvió una pieza", "vuelta %d" % (vuelta + 1))
        return base, "banco", True

    @staticmethod
    def _leer(crudo, base):
        try:
            datos = json.loads(crudo[crudo.index("{"):crudo.rindex("}") + 1])
        except (ValueError, AttributeError):
            return None
        if not isinstance(datos, dict) or not isinstance(datos.get("posteo"), str):
            return None
        pieza = dict(base, posteo=datos["posteo"].strip(), placas=[], guion="")
        if base["formato"] == "carrusel":
            placas = datos.get("placas")
            if not isinstance(placas, list):
                return None
            for x in placas[:10]:
                if not (isinstance(x, dict) and isinstance(x.get("titulo"), str) and isinstance(x.get("texto", ""), str)):
                    return None
                pieza["placas"].append({"titulo": x["titulo"].strip(), "texto": (x.get("texto") or "").strip()})
        else:
            if not isinstance(datos.get("guion"), str):
                return None
            pieza["guion"] = datos["guion"].strip()
        return pieza

    # --- Diseñadora: arma lo que ve Antonela ---

    def armar(self, pieza, hoy):
        c = self.cierre
        partes = ["Para Instagram · %s · %s" % (fecha_linda(hoy), pieza["formato"].capitalize()),
                  "Tema: %s (%s · %s)" % (pieza["titulo"], pieza["pilar"], pieza["molde"]),
                  "Por qué hoy: " + pieza["por_que"], "",
                  POSTEO, pieza["posteo"], "", c["cta"], "", c["hashtags"], ""]
        if pieza["formato"] == "carrusel":
            titulo, _, texto = c["placa_cierre"].partition("|")
            placas = pieza["placas"] + [{"titulo": titulo.strip(), "texto": texto.strip()}]
            partes.append(PLACAS)
            for i, x in enumerate(placas, 1):
                partes += ["%d. %s" % (i, x["titulo"]), x["texto"], ""]
            partes.append("CÓMO ARMARLO EN CANVA")
        else:
            partes += [GUION, pieza["guion"], "", "CÓMO GRABARLO"]
        foto = self.fotos.get(pieza.get("foto", ""))
        for clave, linea in self.guia[pieza["formato"]].items():
            if clave == "foto_elegida" and foto:
                partes.append("- " + linea.format(foto=foto))
            elif clave not in ("foto_elegida",) and not (clave == "foto" and foto):
                partes.append("- " + linea)
        return "\n".join(partes).strip()

    # --- el contenido del día ---

    def preparar(self, pedido="", ahora=None):
        hoy = (ahora or datetime.now()).date()
        m = self.mensajes
        if not buscar(pedido, self.frases_otra):
            for h in self.almacen.piezas(fecha=hoy.isoformat()):
                if h["estado"] in ("esperando", "aprobado"):
                    return m["ya_hay" if h["estado"] == "esperando" else "ya_aprobada"].format(
                        formato=h["formato"], titulo=h["titulo"])
        esperando = self.cola.cuantas_esperando("instagram")
        if esperando >= self.tope:
            return m["tope"].format(n=esperando)
        base = self.elegir(pedido, hoy)
        if base is None:
            return m["sin_temas"]
        pieza, origen, uso_base = self.escribir(base)
        id_ = self.cola.pedir(NOMBRE, self.armar(pieza, hoy), tipo="instagram")
        self.almacen.guardar_pieza(hoy.isoformat(), base["tema"], base["titulo"], base["pilar"], base["molde"],
                                   base["formato"], origen, id_)
        respuesta = m["preparada"].format(formato=base["formato"], titulo=base["titulo"])
        return respuesta + (" " + m["preparada_base"] if uso_base else "")

    def atender(self, texto, ahora=None):
        return self.preparar(texto, ahora)

    def tarea_diaria(self, ahora=None):
        """La tarea automática `contenido_diario` (apagada hasta que la prueben)."""
        return self.preparar("", ahora)
