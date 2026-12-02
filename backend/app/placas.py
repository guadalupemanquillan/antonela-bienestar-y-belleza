"""Las placas del carrusel como imágenes terminadas (UJ-17, guía de carruseles del Día 13).

La Diseñadora arma un "spec" (la lista de placas: portada, contenido y cierre) y este motor lo dibuja
como PNG de 1080 x 1350 con la marca de Antonela (`config/marca.json`):
- Fuentes dentro del repo (`backend/app/marca/fuentes/`, licencia libre OFL): en un servidor no hay fuentes.
- Fondo como la portada de la web: degradé rosa + "aurora" + tarjeta de vidrio detrás del texto.
- Mide el bloque de texto completo antes de ubicarlo y lo centra en el espacio libre, un poco arriba del centro.
- Si el texto no entra, achica de a poco hasta el mínimo de la marca y devuelve un aviso. Nunca corta texto.
- Margen del 10% en los bordes. Control de calidad automático (`revisar`).
- Fotos: solo las reales de Antonela (`frontend/web/fotos/`), nunca caras de clientas ni fotos inventadas.
No guarda nada ni publica nada: dibuja cuando Antonela las mira o las descarga.
"""
import io
import json
import re
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

from .config import ROOT
from .skills import normalizar

FUENTES = Path(__file__).resolve().parent / "marca" / "fuentes"
_FOTO_VALIDA = re.compile(r"^[a-z0-9-]{1,60}$")
_NO_ACENTO = {"para", "como", "cómo", "que", "qué", "una", "unas", "uno", "unos", "las", "los", "del", "con",
              "sin", "por", "pero", "más", "mas", "este", "esta", "esto", "todo", "todas", "todos", "solo"}


class PlacasError(Exception):
    pass


def cargar_marca(ruta=None):
    with open(ruta or ROOT / "config" / "marca.json", encoding="utf-8") as f:
        return json.load(f)


def contar_palabras(texto):
    return len(re.findall(r"\w+", texto or ""))


def _limpia(palabra):
    return normalizar(re.sub(r"[^\w]", "", palabra))


def elegir_acento(titulo, acento=None):
    """La palabra destacada en rosa: la que pidió la pieza (si está en el título) o la más larga con sentido."""
    palabras = titulo.split()
    if acento and _limpia(acento) in {_limpia(p) for p in palabras}:
        return acento
    candidatas = [p for p in palabras if len(_limpia(p)) >= 4 and _limpia(p) not in {normalizar(x) for x in _NO_ACENTO}]
    if not candidatas:
        candidatas = palabras
    return max(reversed(candidatas), key=lambda p: len(_limpia(p))) if candidatas else ""


def spec_carrusel(placas, placa_cierre, foto=None, pilar=""):
    """De las placas del banco (más la de cierre) al spec que dibuja el motor."""
    spec = []
    for i, x in enumerate(placas):
        spec.append({"tipo": "portada" if i == 0 else "contenido", "titulo": x["titulo"], "texto": x.get("texto", ""),
                     "acento": elegir_acento(x["titulo"], x.get("acento"))})
    titulo, _, texto = placa_cierre.partition("|")
    spec.append({"tipo": "cierre", "titulo": titulo.strip(), "texto": texto.strip(),
                 "acento": elegir_acento(titulo.strip())})
    if foto and _FOTO_VALIDA.match(foto):
        spec[0]["foto"] = foto
    if pilar:
        spec[0]["pilar"] = pilar
    return spec


class Placas:
    def __init__(self, marca=None, raiz=None):
        self.m = marca or cargar_marca()
        self.raiz = Path(raiz or ROOT)
        self.w, self.h = self.m["tamano"]
        self.mx, self.my = round(self.w * self.m["margen"]), round(self.h * self.m["margen"])
        self._fondos = {}

    # --- fuentes y medidas ---

    def fuente(self, rol, tamano):
        f = self.m["fuentes"][rol]
        return _fuente(str(FUENTES / f["archivo"]), int(f["peso"]), int(tamano))

    @staticmethod
    def _alto_linea(fuente, factor):
        sube, baja = fuente.getmetrics()
        return round((sube + baja) * factor)

    @staticmethod
    def _partir(texto, fuente, ancho):
        """Parte el texto en renglones que entran en `ancho`. Nunca corta palabras ni texto.
        Devuelve (renglones, entra): entra=False si una palabra sola ya es más ancha."""
        renglones, actual, entra = [], "", True
        for palabra in texto.split():
            prueba = (actual + " " + palabra).strip()
            if fuente.getlength(prueba) <= ancho or not actual:
                actual = prueba
            else:
                renglones.append(actual)
                actual = palabra
            if fuente.getlength(palabra) > ancho:
                entra = False
        if actual:
            renglones.append(actual)
        return renglones, entra

    # --- dónde va cada cosa ---

    def cajas(self, placa):
        """Las zonas fijas de una placa: etiqueta, foto, texto, logo y flecha (todo dentro del margen)."""
        mx, my, w, h = self.mx, self.my, self.w, self.h
        logo = self.m["logo_alto"]
        etq = self.m["tamanos"]["etiqueta"]
        zonas = {"logo": (w // 2 - logo // 2, h - my - logo, w // 2 + logo // 2, h - my),
                 "flecha": (w - mx - 70, h - my - logo // 2 - 22, w - mx, h - my - logo // 2 + 22)}
        arriba, abajo = my, h - my - logo - 36
        if placa["tipo"] == "portada":
            alto_etq = self.m["tamanos"]["firma"] + 14
            zonas["etiqueta"] = (mx, my, w - mx, my + alto_etq)
            arriba = my + alto_etq + 24
        elif placa["tipo"] != "cierre":
            zonas["etiqueta"] = (mx, my, w - mx, my + etq + 8)
            arriba = my + etq + 40
        else:
            alto_firma = self.m["tamanos"]["firma"] + 20
            zonas["firma"] = (mx, abajo - alto_firma, w - mx, abajo)
            abajo -= alto_firma + 24
        if placa.get("foto") and self.ruta_foto(placa["foto"]):
            alto = round((w - 2 * mx) * 0.42)
            zonas["foto"] = (mx, arriba, w - mx, arriba + alto)
            arriba += alto + 32
        zonas["texto"] = (mx, arriba, w - mx, abajo)
        return zonas

    def ubicar(self, placa):
        """Mide el bloque completo (título + texto) y busca el tamaño más grande que entra.
        Devuelve (lineas, avisos, tarjeta): cada línea es (rol, texto, x, y, fuente); la tarjeta de vidrio
        va alrededor del bloque, con su relleno, siempre dentro del margen."""
        t = self.m["tamanos"]
        t_max, t_min = t["titulo_portada"] if placa["tipo"] == "portada" else t["titulo"]
        b_max, b_min = t["texto"]
        rx, ry = self.m["vidrio"]["relleno"]
        z0, z1, z2, z3 = self.cajas(placa)["texto"]
        x0, y0, x1, y1 = z0 + rx, z1 + ry, z2 - rx, z3 - ry
        ancho, alto = x1 - x0, y1 - y0
        avisos, elegido = [], None
        for tam in range(t_max, t_min - 1, -2):
            prop = (tam - t_min) / max(1, t_max - t_min)
            tam_b = round(b_min + (b_max - b_min) * prop)
            ft, fb = self.fuente("titulo", tam), self.fuente("texto", tam_b)
            lt, ok_t = self._partir(placa["titulo"], ft, ancho)
            lb, ok_b = self._partir(placa.get("texto", ""), fb, ancho)
            ht, hb = self._alto_linea(ft, 1.02), self._alto_linea(fb, 1.45)
            separacion = round(tam * 0.45) if lb else 0
            bloque = len(lt) * ht + separacion + len(lb) * hb
            elegido = (ft, fb, lt, lb, ht, hb, separacion, bloque)
            if ok_t and ok_b and bloque <= alto:
                break
        else:
            avisos.append("la placa \"%s\" no entra ni con la letra más chica: hay que acortarla"
                          % placa["titulo"])
        ft, fb, lt, lb, ht, hb, separacion, bloque = elegido
        y = y0 + max(0, round((alto - bloque) * 0.42))   # centrado, un poco arriba del centro
        tarjeta = (z0, y - ry, z2, y + bloque + ry)
        lineas = []
        for r in lt:
            lineas.append(("titulo", r, x0 + (ancho - ft.getlength(r)) / 2, y, ft))
            y += ht
        y += separacion
        for r in lb:
            lineas.append(("texto", r, x0 + (ancho - fb.getlength(r)) / 2, y, fb))
            y += hb
        return lineas, avisos, tarjeta

    def ruta_foto(self, nombre):
        if not nombre or not _FOTO_VALIDA.match(nombre):
            return None
        ruta = self.raiz / self.m["fotos"] / (nombre + ".jpg")
        return ruta if ruta.is_file() else None

    # --- control de calidad (guía de carruseles, punto 5) ---

    def revisar(self, spec):
        avisos = []
        if not 5 <= len(spec) <= 10:
            avisos.append("el carrusel tiene %d placas; tienen que ser entre 5 y 10" % len(spec))
        if not spec or spec[-1]["tipo"] != "cierre":
            avisos.append("falta la placa de cierre (la que invita a escribir)")
        if spec and contar_palabras(spec[0]["titulo"]) > 7:
            avisos.append("la portada tiene más de 7 palabras")
        for i, p in enumerate(spec, 1):
            if contar_palabras(p["titulo"] + " " + p.get("texto", "")) > 50:
                avisos.append("la placa %d tiene más de 50 palabras" % i)
            if not p.get("acento") or _limpia(p["acento"]) not in {_limpia(x) for x in p["titulo"].split()}:
                avisos.append("la placa %d no tiene la palabra destacada dentro del título" % i)
            if p.get("foto") and not self.ruta_foto(p["foto"]):
                avisos.append("no encontré la foto \"%s\": la placa sale sin foto" % p["foto"])
            avisos += self.ubicar(p)[1]
        return avisos

    # --- dibujar ---

    def dibujar(self, spec, n):
        """La placa número n (desde 1) como PNG."""
        if not 1 <= n <= len(spec):
            raise PlacasError("Esa placa no existe.")
        placa, ultima = spec[n - 1], n == len(spec)
        c = self.m["colores"]
        cierre = placa["tipo"] == "cierre"
        img = self.fondo(cierre).copy()
        zonas = self.cajas(placa)
        lineas, _, tarjeta = self.ubicar(placa)
        self._vidrio(img, tarjeta, cierre)
        d = ImageDraw.Draw(img)
        if "etiqueta" in zonas:
            x0, y0, x1, _ = zonas["etiqueta"]
            if placa["tipo"] == "portada":   # la frase "a mano", como en la web
                f = self._ajustar("firma", self.m["etiqueta_portada"], x1 - x0, self.m["tamanos"]["firma"])
                d.text(((x0 + x1) / 2, y0), self.m["etiqueta_portada"], font=f, fill=c["acento"], anchor="ma")
            else:
                f = self.fuente("etiqueta", self.m["tamanos"]["etiqueta"])
                d.text(((x0 + x1) / 2, y0), "%d / %d" % (n, len(spec)), font=f, fill=c["etiqueta"], anchor="ma")
        if "firma" in zonas:
            x0, y0, x1, _ = zonas["firma"]
            f = self._ajustar("firma", self.m["firma_cierre"], x1 - x0, self.m["tamanos"]["firma"])
            d.text(((x0 + x1) / 2, y0), self.m["firma_cierre"], font=f, fill=c["cierre_acento"], anchor="ma")
        if "foto" in zonas:
            self._pegar_foto(img, self.ruta_foto(placa["foto"]), zonas["foto"])
        acento = _limpia(placa.get("acento", ""))
        for rol, renglon, x, y, f in lineas:
            if rol == "texto":
                d.text((x, y), renglon, font=f, fill=c["cierre_texto" if cierre else "texto"])
                continue
            espacio = f.getlength(" ")
            for palabra in renglon.split(" "):
                destacada = acento and _limpia(palabra) == acento
                color = c[("cierre_" if cierre else "") + ("acento" if destacada else "titulo")]
                d.text((x, y), palabra, font=f, fill=color)
                x += f.getlength(palabra) + espacio
        self._pegar_logo(img, zonas["logo"])
        if not ultima:
            self._flecha(d, zonas["flecha"], c["acento"])
        salida = io.BytesIO()
        img.save(salida, "PNG", optimize=True)
        return salida.getvalue()

    def _ajustar(self, rol, texto, ancho, tamano):
        """La fuente más grande (hasta `tamano`) con la que `texto` entra en `ancho` en un renglón."""
        while tamano > 20 and self.fuente(rol, tamano).getlength(texto) > ancho:
            tamano -= 2
        return self.fuente(rol, tamano)

    def fondo(self, cierre=False):
        """El fondo de la portada de la web: degradé radial desde arriba + "aurora" (manchas suaves y borrosas
        que se mezclan con multiply). Se calcula chico y se agranda: queda liso y es rápido."""
        clave = "cierre" if cierre else "claro"
        if clave not in self._fondos:
            f = self.m["fondo_cierre" if cierre else "fondo"]
            chico = (self.w // 8, self.h // 8)
            paradas = [(p, Image.new("RGB", (1, 1), col).getpixel((0, 0))) for p, col in f["degrade"]]
            img = Image.new("RGB", chico)
            px = img.load()
            rx, ry = chico[0] * f["radio"][0], chico[1] * f["radio"][1]   # elipse de 120% x 80%, centro arriba
            for y in range(chico[1]):
                for x in range(chico[0]):
                    t = min(1.0, ((x - chico[0] / 2) ** 2 / rx ** 2 + y ** 2 / ry ** 2) ** 0.5)
                    for (p0, c0), (p1, c1) in zip(paradas, paradas[1:]):
                        if t <= p1:
                            k = (t - p0) / max(1e-6, p1 - p0)
                            px[x, y] = tuple(round(a + (b - a) * k) for a, b in zip(c0, c1))
                            break
                    else:
                        px[x, y] = paradas[-1][1]
            capa = Image.new("RGB", chico, "white")
            dc = ImageDraw.Draw(capa)
            lado = max(chico) * f["aurora_tamano"]
            for color, (fx, fy) in zip(f["aurora"], f["aurora_lugar"]):
                x, y = fx * chico[0], fy * chico[1]
                dc.ellipse((x, y, x + lado, y + lado), fill=color)
            capa = capa.filter(ImageFilter.GaussianBlur(60 / 8))
            img = Image.blend(img, ImageChops.multiply(img, capa), f["aurora_opacidad"])
            self._fondos[clave] = img.resize((self.w, self.h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))
        return self._fondos[clave]

    def _vidrio(self, img, caja, cierre):
        """La tarjeta de vidrio de la web (blanco al 58% con borde rosa) detrás del texto."""
        v = self.m["vidrio"]
        capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(capa).rounded_rectangle(caja, radius=v["radio"], fill=tuple(v["cierre" if cierre else "relleno_color"]),
                                               outline=tuple(v["borde"]), width=2)
        img.paste(Image.alpha_composite(img.convert("RGBA"), capa).convert("RGB"))

    def _pegar_foto(self, img, ruta, caja):
        x0, y0, x1, y1 = caja
        foto = ImageOps.fit(Image.open(ruta).convert("RGB"), (x1 - x0, y1 - y0), Image.LANCZOS)
        mascara = Image.new("L", foto.size, 0)
        ImageDraw.Draw(mascara).rounded_rectangle((0, 0, foto.size[0] - 1, foto.size[1] - 1), radius=36, fill=255)
        img.paste(foto, (x0, y0), mascara)

    def _pegar_logo(self, img, caja):
        ruta = self.raiz / self.m["logo"]
        if not ruta.is_file():
            return
        x0, y0, x1, y1 = caja
        lado = x1 - x0
        logo = Image.open(ruta).convert("RGB")
        borde = round(min(logo.size) * 0.035)   # el logo es un círculo sobre un cuadrado: se recorta el círculo
        logo = ImageOps.fit(logo.crop((borde, borde, logo.size[0] - borde, logo.size[1] - borde)), (lado * 3, lado * 3),
                            Image.LANCZOS).resize((lado, lado), Image.LANCZOS)
        mascara = Image.new("L", (lado * 4, lado * 4), 0)
        ImageDraw.Draw(mascara).ellipse((0, 0, lado * 4 - 1, lado * 4 - 1), fill=255)
        img.paste(logo, (x0, y0), mascara.resize((lado, lado), Image.LANCZOS))

    @staticmethod
    def _flecha(d, caja, color):
        """Indicador de "deslizá": una flechita chica abajo a la derecha (en todas menos la última)."""
        x0, y0, x1, y1 = caja
        medio = (y0 + y1) // 2
        d.line((x0, medio, x1, medio), fill=color, width=5)
        d.line((x1 - 20, y0 + 2, x1, medio, x1 - 20, y1 - 2), fill=color, width=5, joint="curve")


@lru_cache(maxsize=32)
def _fuente(ruta, peso, tamano):
    try:
        f = ImageFont.truetype(ruta, tamano)
    except OSError:
        raise PlacasError("Falta la fuente %s en backend/app/marca/fuentes/." % Path(ruta).name)
    try:
        f.set_variation_by_axes([peso])
    except (OSError, AttributeError, ValueError):
        pass   # fuente sin ejes de peso: se usa como viene
    return f
