"""Cola de aprobaciones (IT-8): nada sale hacia una clienta sin el OK de Antonela.

Cómo funciona:
1. Un agente deja un borrador con `pedir()`. Queda "esperando".
2. Antonela lo ve en el celular y decide: `aprobar()` (tal cual o corregido) o `descartar()`.
3. Solo lo "aprobado" va a poder salir. El envío por WhatsApp es de M2: esta cola NO envía nada.
   Si es una novedad para la web (tipo "web"), al aprobarla se publica en la página.
   Si es contenido para Instagram (tipo "instagram"), aprobarlo NO publica nada: Antonela lo copia y lo sube ella.

Reglas (las hace cumplir la base, storage.py):
- Solo Antonela decide. Si lo intenta un agente, sale PermisoDenegado.
- Una decisión no se cambia ni se borra.
En la actividad se anota el número de la aprobación y el agente, nunca el texto ni la clienta.
"""
from .storage import ANTONELA, TIPOS_APROBACION, AlmacenError


class YaDecidida(AlmacenError):
    pass


class ColaAprobaciones:
    def __init__(self, almacen):
        self.almacen = almacen

    def pedir(self, agente, borrador, clienta_id=None, tipo="mensaje", clase="novedad", vence=None):
        """Un agente deja un mensaje (para una clienta) o una novedad (para la web). Devuelve el número."""
        borrador = (borrador or "").strip()
        if not borrador:
            raise AlmacenError("El borrador está vacío.")
        if agente == ANTONELA:
            raise AlmacenError("La cola es para los mensajes de los agentes.")
        if tipo not in TIPOS_APROBACION:
            raise AlmacenError("Tipo de aprobación no válido.")
        id_ = self.almacen.insertar_aprobacion(agente, borrador, clienta_id, tipo)
        if tipo == "web":
            self.almacen.guardar_datos_web(id_, clase, vence)
        self.almacen.registrar_actividad(agente, "pidió aprobación", "aprobación #%d" % id_)
        return id_

    def esperando(self):
        return self.almacen.aprobaciones("esperando")

    def cuantas_esperando(self, tipo=None):
        return self.almacen.contar_aprobaciones("esperando", tipo)

    def aprobar(self, id_, actor, texto_final=None):
        """Antonela aprueba. Si lo corrigió, se guarda su versión; si no, el borrador tal cual."""
        a = self._buscar(id_)
        final = (texto_final or "").strip() or a["borrador"]
        self._decidir(id_, "aprobado", actor, final)
        if a.get("tipo") == "web":   # una novedad para la página: con el OK, se publica
            meta = self.almacen.datos_web(id_)
            self.almacen.publicar_novedad(final, id_, meta["clase"], meta["vence"])
        corregido = final != a["borrador"]
        self.almacen.registrar_actividad(actor, "aprobó" + (" con cambios" if corregido else ""),
                                         "aprobación #%d" % id_)

    def descartar(self, id_, actor):
        self._buscar(id_)
        self._decidir(id_, "descartado", actor, None)
        self.almacen.registrar_actividad(actor, "descartó", "aprobación #%d" % id_)

    def texto_aprobado(self, id_):
        """Lo que puede salir: solo si está aprobado. Si no, None."""
        a = self.almacen.aprobacion(id_)
        if not a or a["estado"] != "aprobado":
            return None
        return a["texto_final"] or a["borrador"]

    def _buscar(self, id_):
        a = self.almacen.aprobacion(id_)
        if not a:
            raise AlmacenError("No existe esa aprobación.")
        return a

    def _decidir(self, id_, estado, actor, texto_final):
        if not self.almacen.decidir_aprobacion(id_, estado, actor, texto_final):
            raise YaDecidida("Esa ya la decidiste antes.")
