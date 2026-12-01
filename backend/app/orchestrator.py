"""Orquestador de Bienestar y belleza: recibe los pedidos de Antonela, los reparte y arma el reporte.

Es como una recepcionista: NO hace el trabajo de los otros agentes.
- Decide por las palabras clave de su skill `derivar-pedidos` (se pueden editar).
- Primero frena lo que no hace ningún agente: tocar turnos o señas, plata, borrar.
- Le habla a Antonela con los textos de su skill `avisar-a-antonela`.
- Anota cada cosa que entra según su skill `registrar-actividad` (sin datos de clientas).
- Arma el reporte del día con su skill `armar-reporte` (el código cuenta; la IA no inventa números).
No le importa de dónde viene el texto (línea de comandos hoy; panel del celular en IT-7).
"""
from datetime import date, datetime, timedelta

from .approvals import ColaAprobaciones
from .cierres import interpretar
from .disponibilidad import a_min, fecha_linda, proximos_dias
from .llm import LLMError
from .skills import buscar, cargar, normalizar
from .storage import ANTONELA

ACTOR = "orquestador"
REPORTE = "reporte"        # el único pedido que resuelve el Orquestador mismo
NO_LO_HACE = "no_lo_hace"  # turnos, plata o borrar: ningún agente lo hace
HORARIOS = "horarios"      # cerrar, abrir o consultar horarios: orden directa de Antonela


class Orquestador:
    def __init__(self, config, llm, almacen, skills_dir=None):
        self.config = config
        self.llm = llm
        self.almacen = almacen
        self.cola = ColaAprobaciones(almacen)
        self.sk_derivar = cargar("orquestador", "derivar-pedidos", skills_dir)
        self.sk_avisar = cargar("orquestador", "avisar-a-antonela", skills_dir)
        self.sk_reporte = cargar("orquestador", "armar-reporte", skills_dir)
        self.rutas = self.sk_derivar.lista("Palabras clave por agente")
        self.prioridad = self.sk_derivar.lista("Prioridad")
        self.prohibidos = self.sk_derivar.lista("Lo que no hace ningún agente")
        self.mensajes = self.sk_avisar.textos("Mensajes")
        self.textos_reporte = self.sk_reporte.textos("Mensajes")
        sk_horarios = cargar("orquestador", "cerrar-horarios", skills_dir)
        self.frases_cerrar = sk_horarios.lista("Para cerrar").get("cerrar", [])
        self.frases_abrir = sk_horarios.lista("Para volver a abrir").get("abrir", [])
        self.frases_consultar = sk_horarios.lista("Para consultar").get("consultar", [])
        self.textos_horarios = sk_horarios.textos("Mensajes")
        # Agentes especialistas ya armados (los que dicen "construido": true en config/agents.json).
        from .agents import REGISTRO
        self.especialistas = {nombre: clase(config, llm, almacen, skills_dir)
                              for nombre, clase in REGISTRO.items()
                              if config["agents"].get(nombre, {}).get("construido")}

    # --- skill: derivar-pedidos ---

    def que_no_hace(self, texto):
        """Si el pedido es tocar turnos o señas, plata o borrar, devuelve cuál. Si no, None."""
        for tema, frases in self.prohibidos.items():
            if buscar(texto, frases):
                return tema
        return None

    def elegir(self, texto):
        for agente, palabras in self.prioridad.items():
            if buscar(texto, palabras):
                return agente
        mejor, puntos = None, 0
        for agente, palabras in self.rutas.items():   # en empate gana el de más arriba en la skill
            n = len(buscar(texto, palabras))
            if n > puntos:
                mejor, puntos = agente, n
        if mejor:
            return mejor
        if self.llm.activo:
            try:
                resp = normalizar(self.llm.complete(self.sk_derivar.cuerpo, texto[:1000], fallback="ninguno"))
                resp = resp.strip(" .`")
                if resp == REPORTE or resp in self.config["agents"]:
                    return resp
            except LLMError:
                pass
        return None

    def atender(self, texto, ahora=None):
        """Devuelve (a quién se lo pasó o None, respuesta para Antonela)."""
        if not (texto or "").strip():
            return None, self.mensajes["vacio"]
        try:
            tema = self.que_no_hace(texto)
            if tema:
                self._anotar("recibió un pedido", "no lo hace ningún agente: %s" % tema)
                return NO_LO_HACE, self.mensajes[tema]
            respuesta = self.horarios(texto, ahora)
            if respuesta:
                self._anotar("recibió un pedido", "horarios")
                return HORARIOS, respuesta
            agente = self.elegir(texto)
            self._anotar("recibió un pedido", "derivado a %s" % (agente or "nadie"))
            if agente is None:
                return None, self.mensajes["no_entiendo"]
            if agente == REPORTE:
                return REPORTE, self.armar_reporte(ahora)
            info = self.config["agents"].get(agente, {})
            if not info.get("construido") or agente not in self.especialistas:
                nombre = info.get("nombre_visible", agente)
                return agente, self.mensajes["no_construido"].format(agente=nombre)
            return agente, self.especialistas[agente].atender(texto, ahora)
        except Exception as e:   # a Antonela nunca le mostramos detalles técnicos
            self._anotar("error", type(e).__name__)
            return None, self.mensajes["error"]

    # --- skill: cerrar-horarios (orden directa de Antonela) ---

    def horarios(self, texto, ahora=None):
        """Si el pedido es cerrar, abrir o consultar horarios, lo resuelve y devuelve la respuesta. Si no, None."""
        hoy = (ahora or datetime.now()).date()
        t = self.textos_horarios
        if buscar(texto, self.frases_consultar):
            cerrados = [d for d in proximos_dias(self.almacen, hoy) if d["cerrado_por_antonela"]]
            if not cerrados:
                return t["lista_vacia"]
            partes = []
            for d in cerrados:
                f = fecha_linda(date.fromisoformat(d["fecha"]))
                partes.append(f + (" (abierto " + ", ".join("%s a %s" % (x["desde"], x["hasta"]) for x in d["franjas"]) + ")"
                                   if d["franjas"] else " (todo el día)"))
            return t["lista"].format(cierres="; ".join(partes))
        pedido = interpretar(texto, hoy, self.frases_cerrar, self.frases_abrir)
        if not pedido:
            return None
        if not pedido["fechas"]:
            return t["sin_fecha"]
        if pedido["accion"] == "abrir":
            partes = []
            for f in pedido["fechas"]:
                n = self.almacen.abrir_horarios_del_dia(f.isoformat(), ANTONELA)
                partes.append(t["abierto" if n else "no_estaba"].format(dia=fecha_linda(f)))
                if n:
                    self.almacen.registrar_actividad(ANTONELA, "volvió a abrir horarios (por chat)", f.isoformat())
            return "\n".join(partes)
        return self._cerrar(pedido)

    def _cerrar(self, pedido):
        t = self.textos_horarios
        horario = {h["dia_semana"]: h for h in self.almacen.horario()}
        partes, afectados, cerrados = [], [], []
        for f in pedido["fechas"]:
            base, dia = horario.get(f.weekday()), fecha_linda(f)
            if not base:
                partes.append(t["ya_cerrado"].format(dia=dia))
                continue
            desde = base["desde"] if pedido["desde"] in (None, "apertura") else pedido["desde"]
            hasta = base["hasta"] if pedido["hasta"] in (None, "cierre") else pedido["hasta"]
            desde, hasta = max(desde, base["desde"]), min(hasta, base["hasta"])
            if desde >= hasta:
                partes.append(t["franja_invalida"].format(dia=dia))
                continue
            todo = desde == base["desde"] and hasta == base["hasta"]
            self.almacen.cerrar_horario(f.isoformat(), None if todo else desde, None if todo else hasta,
                                        ANTONELA, "pedido por chat")
            self.almacen.registrar_actividad(ANTONELA, "cerró horarios (por chat)",
                                             f.isoformat() + ("" if todo else " %s-%s" % (desde, hasta)))
            partes.append(t["cerrado_dia"].format(dia=dia) if todo
                          else t["cerrado_franja"].format(dia=dia, desde=desde, hasta=hasta))
            cerrados.append(dia)
            for x in self.almacen.turnos_del_dia(f.isoformat()):
                if a_min(desde) <= a_min(x["inicio"][11:16]) < a_min(hasta):
                    afectados.append("%s %s %s" % (x["clienta_nombre"] or "sin nombre", dia, x["inicio"][11:16]))
        if cerrados:
            partes.append(t["aviso_web"])
            if afectados:
                partes.append(t["turnos_afectados"].format(turnos=", ".join(afectados)))
            partes.append(t["deshacer"].format(dia=cerrados[0]))
        return "\n".join(partes)

    # --- skill: armar-reporte ---

    def datos_reporte(self, ahora=None):
        """Los números del reporte, contados por el código (nunca por la IA)."""
        ahora = ahora or datetime.now()
        hoy = ahora.strftime("%Y-%m-%d")
        manana = (ahora + timedelta(days=1)).strftime("%Y-%m-%d")
        actividad_hoy = self.almacen.actividad(limite=10000, desde=hoy)
        turnos = self.almacen.turnos_del_dia(manana)
        return {
            "esperando_ok": self.cola.cuantas_esperando(),
            "consultas_hoy": sum(1 for a in actividad_hoy
                                 if a["actor"] == "recepcionista" and a["accion"] == "recibió una consulta"),
            "turnos_manana": len(turnos),
            "sin_confirmar": [x["clienta_nombre"] or "sin nombre" for x in turnos if not x["confirmo_clienta"]],
            "senas_pendientes": self.almacen.contar_senas_pendientes(desde=hoy),
            "pedidos_hoy": sum(1 for a in actividad_hoy
                               if a["actor"] == ACTOR and a["accion"] == "recibió un pedido"),
            "clics_turno_hoy": sum(1 for a in actividad_hoy
                                   if a["actor"] == "web" and a["accion"] == "clic en pedir turno"),
        }

    def armar_reporte(self, ahora=None, datos=None):
        d = datos or self.datos_reporte(ahora)
        t = self.textos_reporte
        partes = [t["aprobar"].format(n=d["esperando_ok"]) if d["esperando_ok"] else t["nada_para_aprobar"],
                  t["consultas"].format(n=d["consultas_hoy"])]
        if not d["turnos_manana"]:
            partes.append(t["sin_turnos_manana"])
        else:
            partes.append(t["turnos_manana"].format(n=d["turnos_manana"]))
            partes.append(t["sin_confirmar"].format(nombres=", ".join(d["sin_confirmar"])) if d["sin_confirmar"]
                          else t["todas_confirmaron"])
        partes.append(t["senas"].format(n=d["senas_pendientes"]))
        partes.append(t["clics"].format(n=d["clics_turno_hoy"]))
        partes.append(t["pedidos"].format(n=d["pedidos_hoy"]))
        return "\n".join(partes)

    # --- skill: registrar-actividad ---

    def _anotar(self, accion, referencia=""):
        self.almacen.registrar_actividad(ACTOR, accion, referencia)
