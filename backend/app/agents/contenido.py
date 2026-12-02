"""Equipo de contenido para Instagram (UJ-7, Día 13 del curso, adaptado a Antonela).

Cuatro roles que comparten un tablero (la tabla piezas_contenido) y la cola de aprobaciones:
- Radar: elige los temas del día del banco de piezas (sale del folleto). Lo decide el código: un tema distinto
  para cada publicación del paquete, temporada, molde distinto al anterior y lo que hace más tiempo que no sale.
  Todavía no mira cuentas de afuera.
- Guionista: sin IA usa la pieza del banco tal cual; con IA escribe una versión nueva sobre el mismo tema.
- Editora: revisa con código (números nuevos, precios, palabras prohibidas, señales de IA, largos y formato).
  Devuelve hasta 2 veces; si no pasa, se usa la pieza del banco y se avisa.
- Diseñadora: arma las placas del carrusel como imágenes (placas.py) y la guía del reel de texto y del video.
El paquete del día son 3 publicaciones (carrusel, reel de texto, video hablado), cada una por separado en Aprobar
como tipo "instagram". Aprobar NO publica nada: Antonela lo copia, descarga las placas y lo sube ella.
Nunca se agregan precios, números, casos ni resultados que no estén en el banco.
"""
import json
import re
from datetime import datetime

from ..approvals import ColaAprobaciones
from ..disponibilidad import fecha_linda
from ..llm import LLMError
from ..placas import Placas, spec_carrusel
from ..skills import buscar, cargar, normalizar

NOMBRE = "contenido"
FORMATOS = ("carrusel", "reel")                        # los del banco de piezas
DEL_BANCO = {"carrusel": "carrusel", "reel_texto": "carrusel", "video_hablado": "reel"}   # publicación → banco
NOMBRE_FORMATO = {"carrusel": "carrusel", "reel_texto": "reel de texto", "video_hablado": "video hablado", "reel": "reel"}
POSTEO, PLACAS, PANTALLAS, GUION = "TEXTO DEL POSTEO", "TEXTO DE LAS PLACAS", "PANTALLAS DEL REEL", "GUION PARA GRABAR"
_CLAVE = re.compile(r"^\s*-\s*([\w-]+)\s*:\s*(.+?)\s*$")
_EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
_VINETA = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s", re.MULTILINE)
# Qué formato pide Antonela con sus palabras (se mira en este orden).
_PIDE = (("reel_texto", ("texto animado", "reel de texto", "reel con texto", "pantallas")),
         ("carrusel", ("carrusel", "carrousel", "placas")),
         ("video_hablado", ("reel", "reels", "video", "videos", "grabar", "hablando")))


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
        self.paquete = [f for f in radar.textos("Paquete del día") if f in DEL_BANCO] or list(DEL_BANCO)
        reglas = radar.textos("Reglas")
        self.sin_repetir = int(reglas.get("sin_repetir", 6))
        self.tope = int(reglas.get("tope_esperando", 9))
        self.cierre = self.estrategia.textos("Cierre")
        dis = sk("disenadora")
        self.guia = {"carrusel": dis.textos("Guía para carrusel"), "reel_texto": dis.textos("Guía para reel de texto"),
                     "video_hablado": dis.textos("Guía para video hablado")}
        self.fotos = dis.textos("Fotos de Antonela")
        self.motor = Placas()
        dia = sk("contenido-del-dia")
        self.mensajes = dia.textos("Mensajes")
        self.frases_otra = dia.lista("Para pedir otra").get("otra", [])
        # Solo entran al banco las piezas que pasan la revisión de la Editora.
        self.banco = [p for p in leer_banco(sk("banco-de-piezas").cuerpo) if not self.editora.revisar(p, p)]

    # --- Radar: elige el tema ---

    @staticmethod
    def pide_formato(pedido):
        """El formato que pidió Antonela con sus palabras ("un reel de texto", "un video"), o None."""
        for formato, palabras in _PIDE:
            if buscar(pedido, palabras):
                return formato
        return None

    def temas_pedidos(self, pedido):
        """Los temas del banco que nombró Antonela ("algo sobre drenaje")."""
        return [p for p in self.banco if pedido and buscar(pedido, p["palabras"])]

    def elegir(self, pedido, hoy, formato, excluir=()):
        """El tema para una publicación de `formato`. `excluir`: los ya elegidos hoy para otra del paquete."""
        historial = self.almacen.piezas(limite=60)
        hoy_iso = hoy.isoformat()
        excluir = set(excluir)
        de_hoy = {h["tema"] for h in historial if h["fecha"] == hoy_iso} | excluir
        recientes = {h["tema"] for h in historial[:self.sin_repetir]}
        en_temporada = [p for p in self.banco if p["formato"] == DEL_BANCO[formato]
                        and (p["meses"] is None or hoy.month in p["meses"])]
        puntual = [p for p in en_temporada if pedido and buscar(pedido, p["palabras"])]
        if puntual:
            candidatos = [p for p in puntual if p["tema"] not in de_hoy] or \
                [p for p in puntual if p["tema"] not in excluir]
        else:
            candidatos = [p for p in en_temporada if p["tema"] not in recientes | de_hoy] or \
                [p for p in en_temporada if p["tema"] not in de_hoy] or \
                [p for p in en_temporada if p["tema"] not in excluir]
        if not candidatos:
            return None
        ultimo_molde = historial[0]["molde"] if historial else None
        uso = {}
        for i, h in enumerate(historial):
            uso.setdefault(h["tema"], i)
        orden = {p["tema"]: i for i, p in enumerate(self.banco)}
        return min(candidatos, key=lambda p: (p["meses"] is None, p["molde"] == ultimo_molde,
                                              -uso.get(p["tema"], 10 ** 6), orden[p["tema"]]))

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

    def armar(self, pieza, formato, hoy):
        """Lo que ve Antonela en Aprobar. Devuelve (texto, datos, avisos): `datos` va a la tabla de piezas
        (las placas del carrusel y la foto, sin datos de clientas); `avisos`, el control de calidad de las placas."""
        c = self.cierre
        foto = pieza.get("foto") if pieza.get("foto") in self.fotos else None
        partes = ["Para Instagram · %s · %s" % (fecha_linda(hoy), NOMBRE_FORMATO[formato].capitalize()),
                  "Tema: %s (%s · %s)" % (pieza["titulo"], pieza["pilar"], pieza["molde"]),
                  "Por qué hoy: " + pieza["por_que"], "",
                  POSTEO, pieza["posteo"], "", c["cta"], "", c["hashtags"], ""]
        datos, avisos = {"formato": formato, "foto": foto}, []
        if formato == "video_hablado":
            partes += [GUION, pieza["guion"], "", "CÓMO GRABARLO"]
        else:
            titulo, _, texto = c["placa_cierre"].partition("|")
            placas = pieza["placas"] + [{"titulo": titulo.strip(), "texto": texto.strip()}]
            partes.append(PLACAS if formato == "carrusel" else PANTALLAS)
            for i, x in enumerate(placas, 1):
                partes += ["%d. %s" % (i, x["titulo"]), x["texto"], ""]
            if formato == "carrusel":
                datos["placas"] = spec_carrusel(pieza["placas"], c["placa_cierre"], foto, pieza["pilar"])
                avisos = self.motor.revisar(datos["placas"])
                if avisos:
                    partes += ["OJO CON LAS PLACAS"] + ["- " + a for a in avisos] + [""]
                partes.append("CÓMO PUBLICARLO")
            else:
                partes.append("CÓMO ARMARLO")
        for clave, linea in self.guia[formato].items():
            if clave == "foto_elegida":
                if foto:
                    partes.append("- " + linea.format(foto=self.fotos[foto]))
            elif not (clave == "foto" and foto):
                partes.append("- " + linea)
        return "\n".join(partes).strip(), datos, avisos

    # --- el contenido del día ---

    def _lista(self, hechas):
        items = ['%s "%s"' % (NOMBRE_FORMATO.get(f, f), t) for f, t in hechas]
        return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " y " + items[-1]

    def preparar(self, pedido="", ahora=None):
        """Sin pedido puntual: el paquete del día (las publicaciones que falten hoy, cada una con su tema).
        Con un formato, un tema o "otra": una sola publicación."""
        hoy = (ahora or datetime.now()).date()
        m = self.mensajes
        de_hoy = [h for h in self.almacen.piezas(fecha=hoy.isoformat()) if h["estado"] in ("esperando", "aprobado")]
        pide, temas = self.pide_formato(pedido), self.temas_pedidos(pedido)
        if pide or temas or buscar(pedido, self.frases_otra):
            if not pide and temas:
                pide = "carrusel" if temas[0]["formato"] == "carrusel" else "video_hablado"
            if not pide:   # "otra idea": el formato del paquete que menos salió hoy
                cuantas = {f: sum(1 for h in de_hoy if h["formato"] == f) for f in self.paquete}
                pide = min(self.paquete, key=lambda f: cuantas[f])
            formatos, puntual = [pide], pedido
        else:
            hechos = {h["formato"] for h in de_hoy}
            formatos, puntual = [f for f in self.paquete if f not in hechos], ""
            if not formatos:
                return m["ya_hay"].format(lista=self._lista([(h["formato"], h["titulo"]) for h in reversed(de_hoy)]))
        esperando = self.cola.cuantas_esperando("instagram")
        if esperando >= self.tope:
            return m["tope"].format(n=esperando)
        formatos = formatos[:self.tope - esperando]
        hechas, elegidos, avisos, uso_base = [], set(), [], False
        for formato in formatos:
            base = self.elegir(puntual, hoy, formato, elegidos)
            if base is None:
                continue
            elegidos.add(base["tema"])
            pieza, origen, por_base = self.escribir(base)
            texto, datos, avisos_p = self.armar(pieza, formato, hoy)
            id_ = self.cola.pedir(NOMBRE, texto, tipo="instagram")
            self.almacen.guardar_pieza(hoy.isoformat(), base["tema"], base["titulo"], base["pilar"], base["molde"],
                                       formato, origen, id_, datos)
            hechas.append((formato, base["titulo"]))
            avisos += avisos_p
            uso_base = uso_base or por_base
        if not hechas:
            return m["sin_temas"]
        respuesta = m["preparadas" if len(hechas) > 1 or not (pide or temas) else "preparada"].format(
            lista=self._lista(hechas))
        if uso_base:
            respuesta += " " + m["preparada_base"]
        if avisos:
            respuesta += " " + m["avisos_placas"].format(avisos="; ".join(avisos))
        return respuesta

    def atender(self, texto, ahora=None):
        return self.preparar(texto, ahora)

    def tarea_diaria(self, ahora=None):
        """La tarea automática `contenido_diario` (apagada hasta que la prueben)."""
        return self.preparar("", ahora)
