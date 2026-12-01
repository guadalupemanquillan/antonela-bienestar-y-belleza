"""Entiende los pedidos de Antonela para cerrar o volver a abrir horarios (skill `cerrar-horarios`).

Ejemplos que entiende:
  "el jueves no atiendo"              -> cierra el próximo jueves todo el día
  "mañana cerrá de 15 a 19"           -> cierra mañana de 15 a 19
  "el sábado cierro a las 13"         -> cierra el sábado de 13 hasta el cierre
  "el viernes abro a las 12"          -> cierra el viernes desde la apertura hasta las 12
  "no atiendo el 24/12 a la tarde"    -> cierra el 24/12 de 13 hasta el cierre
  "del 24/12 al 26/12 no atiendo"     -> cierra esos 3 días
  "volvé a abrir el jueves"           -> vuelve a abrir el jueves
Las fechas y horas las calcula el código. Si falta el día, se pregunta (no se adivina).
"""
import re
from datetime import date, timedelta

from .disponibilidad import DIAS, MESES
from .skills import buscar, normalizar

DIAS_SIN_ACENTO = [normalizar(d) for d in DIAS]
MEDIODIA = "13:00"   # SUPUESTO: "a la mañana" = hasta las 13; "a la tarde" = desde las 13


def _hora(texto):
    """'15' -> '15:00'; '15:30' / '15.30' -> '15:30'. None si no es una hora válida."""
    m = re.fullmatch(r"(\d{1,2})(?:[:.](\d{2}))?", texto)
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2) or 0)
    return "%02d:%02d" % (h, mi) if 0 <= h <= 23 and 0 <= mi <= 59 else None


def _fecha_numerica(dd, mm, aa, hoy):
    try:
        anio = int(aa) + (2000 if aa and len(aa) == 2 else 0) if aa else hoy.year
        f = date(anio, int(mm), int(dd))
    except ValueError:
        return None
    if not aa and f < hoy:   # "5/1" dicho en diciembre = enero que viene
        f = date(f.year + 1, f.month, f.day)
    return f


def _proximo(dia_semana, hoy, saltar_hoy=False):
    dif = (dia_semana - hoy.weekday()) % 7
    if dif == 0 and saltar_hoy:
        dif = 7
    return hoy + timedelta(days=dif)


def fechas_del_texto(t, hoy):
    """Lista de fechas que nombra el texto (ya normalizado)."""
    # rango "del 24/12 al 26/12"
    m = re.search(r"del? (\d{1,2})/(\d{1,2})(?:/(\d{2,4}))? al (\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?", t)
    if m:
        a = _fecha_numerica(m.group(1), m.group(2), m.group(3), hoy)
        b = _fecha_numerica(m.group(4), m.group(5), m.group(6), hoy)
        if a and b and a <= b and (b - a).days <= 31:
            return [a + timedelta(days=i) for i in range((b - a).days + 1)]
    fechas = []
    for dd, mm, aa in re.findall(r"(?<!\d)(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?(?!\d)", t):
        f = _fecha_numerica(dd, mm, aa, hoy)
        if f:
            fechas.append(f)
    for dd, mes in re.findall(r"(?<!\d)(\d{1,2}) de (" + "|".join(MESES) + r")", t):
        f = _fecha_numerica(dd, MESES.index(mes) + 1, None, hoy)
        if f:
            fechas.append(f)
    sin_franjas = re.sub(r"(a|por|de) la manana", " ", t)
    if re.search(r"pasado manana", sin_franjas):
        fechas.append(hoy + timedelta(days=2))
    elif re.search(r"(?<![a-z])manana", sin_franjas):
        fechas.append(hoy + timedelta(days=1))
    if re.search(r"(?<![a-z])hoy(?![a-z])", t):
        fechas.append(hoy)
    for i, d in enumerate(DIAS_SIN_ACENTO):
        for m in re.finditer(r"(proximo |que viene )?(?<![a-z])" + d + r"(?![a-z])( que viene)?", t):
            if not re.search(r"\d{1,2} de$", t[:m.start()].strip()):
                fechas.append(_proximo(i, hoy, saltar_hoy=bool(m.group(1) or m.group(2))))
    vistos, unicas = set(), []
    for f in fechas:
        if f not in vistos and f >= hoy:
            vistos.add(f)
            unicas.append(f)
    return sorted(unicas)


def franja_del_texto(t):
    """(desde, hasta) con None como 'apertura' o 'cierre'; (None, None) = todo el día."""
    m = re.search(r"de (\d{1,2}(?:[:.]\d{2})?) a (\d{1,2}(?:[:.]\d{2})?)", t)
    if m and _hora(m.group(1)) and _hora(m.group(2)):
        return _hora(m.group(1)), _hora(m.group(2))
    hora = r"(\d{1,2}(?:[:.]\d{2})?)"
    for patron in (r"(?:cierro|cierra|cerra|cerramos)[a-z0-9/ ]{0,30}?a las " + hora, r"(?:desde las|a partir de las) " + hora):
        m = re.search(patron, t)
        if m and _hora(m.group(1)):
            return _hora(m.group(1)), "cierre"
    for patron in (r"(?:abro|abrimos|arranco|empiezo)[a-z0-9/ ]{0,30}?a las " + hora, r"hasta las " + hora):
        m = re.search(patron, t)
        if m and _hora(m.group(1)):
            return "apertura", _hora(m.group(1))
    if re.search(r"(a|por|de) la manana", t):
        return "apertura", MEDIODIA
    if re.search(r"(a|por|de) la tarde", t):
        return MEDIODIA, "cierre"
    return None, None


def interpretar(texto, hoy, frases_cerrar, frases_abrir):
    """Devuelve {'accion': 'cerrar'|'abrir', 'fechas': [...], 'desde', 'hasta'} o None si no es un pedido de este tipo."""
    t = normalizar(re.sub(r"[¿?¡!,;]", " ", texto or ""))
    if buscar(t, frases_abrir):
        accion = "abrir"
    elif buscar(t, frases_cerrar):
        accion = "cerrar"
    else:
        return None
    desde, hasta = franja_del_texto(t)
    return {"accion": accion, "fechas": fechas_del_texto(t, hoy), "desde": desde, "hasta": hasta}
