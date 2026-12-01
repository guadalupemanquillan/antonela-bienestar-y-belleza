"""Qué días y horas está abierto el local: horario de siempre menos los cierres que pidió Antonela.

Lo calcula el código (nunca la IA). Lo usan la web ("Próximos días", "Abierto ahora"),
el Orquestador y, más adelante, la Agenda para ofrecer turnos.
No mira los turnos de las clientas: eso queda para la Agenda.
"""
from datetime import timedelta

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def a_min(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def a_hhmm(minutos):
    return "%02d:%02d" % divmod(minutos, 60)


def restar(franjas, quitar):
    """Franjas abiertas [(desde, hasta)] en minutos, menos una franja cerrada."""
    q0, q1 = quitar
    resultado = []
    for a, b in franjas:
        if q1 <= a or q0 >= b:
            resultado.append((a, b))
            continue
        if q0 > a:
            resultado.append((a, q0))
        if q1 < b:
            resultado.append((q1, b))
    return resultado


def dia(fecha, horario_por_dia, cierres_del_dia):
    """Estado de un día: 'abierto', 'parcial' o 'cerrado', con sus franjas abiertas ('HH:MM')."""
    base = horario_por_dia.get(fecha.weekday())
    if not base:
        franjas, habitual = [], False
    else:
        habitual = True
        franjas = [(a_min(base["desde"]), a_min(base["hasta"]))]
        for c in cierres_del_dia:
            if c["desde"] is None:
                franjas = []
                break
            franjas = restar(franjas, (a_min(c["desde"]), a_min(c["hasta"])))
    if not franjas:
        estado = "cerrado"
    elif habitual and len(franjas) == 1 and franjas[0] == (a_min(base["desde"]), a_min(base["hasta"])):
        estado = "abierto"
    else:
        estado = "parcial"
    return {
        "fecha": fecha.isoformat(),
        "dia": DIAS[fecha.weekday()],
        "estado": estado,
        "cerrado_por_antonela": habitual and estado != "abierto",
        "franjas": [{"desde": a_hhmm(a), "hasta": a_hhmm(b)} for a, b in franjas],
    }


def proximos_dias(almacen, desde, cantidad=14):
    """Los próximos `cantidad` días desde la fecha `desde` (date)."""
    horario = {h["dia_semana"]: h for h in almacen.horario()}
    hasta = desde + timedelta(days=cantidad - 1)
    cierres = {}
    for c in almacen.cierres(desde.isoformat(), hasta.isoformat()):
        cierres.setdefault(c["fecha"], []).append(c)
    return [dia(desde + timedelta(days=i), horario, cierres.get((desde + timedelta(days=i)).isoformat(), []))
            for i in range(cantidad)]


def fecha_linda(fecha):
    """'jueves 3/12'."""
    return "%s %d/%d" % (DIAS[fecha.weekday()], fecha.day, fecha.month)
