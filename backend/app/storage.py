"""Base de datos del sistema de Bienestar y belleza.

Regla del programa: la base es Supabase. Mientras Antonela no tenga su cuenta,
se usa una base local (SQLite) con la MISMA estructura (ver backend/supabase/schema.sql).
Se cambia en config/agents.json -> storage.provider. Los agentes no se enteran.

Reglas que están acá, en el código, y no en las ganas de un agente:
- No existe ninguna función para borrar. Nada se borra.
- Solo Antonela cambia el estado de un turno, marca la seña, decide una aprobación
  y carga precios. Si lo intenta otro, sale PermisoDenegado.
- Los agentes solo pueden crear turnos "pendiente" con seña "pendiente".
- No hay ninguna función para enviar mensajes ni para mover o devolver plata. Las gift cards se
  cobran en Mercado Pago (DEC-12) y solo se marcan pagadas después de preguntarle a MP.

PENDIENTE: los campos de la ficha (pregunta 5) y las duraciones (pregunta 2).
"""
import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from .config import data_dir

ANTONELA = "antonela"
ESTADOS_TURNO = ("pendiente", "confirmado", "movido", "cancelado", "ausente")
ESTADOS_SENA = ("pendiente", "recibida")
ESTADOS_APROBACION = ("esperando", "aprobado", "descartado")
CAMPOS_CLIENTA = ("nombre", "telefono", "origen", "ultima_visita")
CAMPOS_SERVICIO = ("nombre", "precio", "duracion_min", "volver_cada_dias", "activo")

TIPOS_APROBACION = ("mensaje", "web", "instagram")
_TABLA_APROBACIONES = """CREATE TABLE IF NOT EXISTS {nombre} (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agente TEXT NOT NULL,
    clienta_id INTEGER REFERENCES clientas (id),
    tipo TEXT NOT NULL DEFAULT 'mensaje' CHECK (tipo IN ('mensaje', 'web', 'instagram')),
    borrador TEXT NOT NULL,
    texto_final TEXT,
    estado TEXT NOT NULL DEFAULT 'esperando' CHECK (estado IN ('esperando', 'aprobado', 'descartado')),
    creado TEXT NOT NULL,
    decidido TEXT,
    decidido_por TEXT
);
"""
_COLUMNAS_APROBACIONES = "id, agente, clienta_id, tipo, borrador, texto_final, estado, creado, decidido, decidido_por"
# Piezas de contenido (UJ-7 y UJ-17). `datos`: las placas del carrusel y la foto (JSON, nunca datos de clientas).
_TABLA_PIEZAS = """CREATE TABLE IF NOT EXISTS {nombre} (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    tema TEXT NOT NULL,
    titulo TEXT NOT NULL,
    pilar TEXT NOT NULL DEFAULT '',
    molde TEXT NOT NULL DEFAULT '',
    formato TEXT NOT NULL CHECK (formato IN ('carrusel', 'reel', 'reel_texto', 'video_hablado')),
    origen TEXT NOT NULL CHECK (origen IN ('banco', 'ia')),
    aprobacion_id INTEGER REFERENCES aprobaciones (id),
    creado TEXT NOT NULL,
    datos TEXT NOT NULL DEFAULT '{{}}'
);
"""
_COLUMNAS_PIEZAS_VIEJAS = "id, fecha, tema, titulo, pilar, molde, formato, origen, aprobacion_id, creado"

ESQUEMA = """
CREATE TABLE IF NOT EXISTS clientas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL DEFAULT '',
    telefono TEXT NOT NULL DEFAULT '',
    telefono_clave TEXT NOT NULL UNIQUE,
    origen TEXT NOT NULL DEFAULT '',
    fecha_alta TEXT NOT NULL,
    ultima_visita TEXT,
    creado TEXT NOT NULL,
    actualizado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS fichas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    clienta_id INTEGER NOT NULL UNIQUE REFERENCES clientas (id),
    tratamientos TEXT NOT NULL DEFAULT '',
    notas TEXT NOT NULL DEFAULT '',
    creado TEXT NOT NULL,
    actualizado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS servicios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    precio INTEGER CHECK (precio IS NULL OR precio >= 0),
    duracion_min INTEGER CHECK (duracion_min IS NULL OR duracion_min > 0),
    volver_cada_dias INTEGER CHECK (volver_cada_dias IS NULL OR volver_cada_dias > 0),
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    creado TEXT NOT NULL,
    actualizado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS packs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    servicio_id INTEGER NOT NULL REFERENCES servicios (id),
    sesiones INTEGER NOT NULL CHECK (sesiones IN (4, 8)),
    descuento_pct INTEGER NOT NULL CHECK (descuento_pct BETWEEN 0 AND 100),
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    UNIQUE (servicio_id, sesiones)
);
CREATE TABLE IF NOT EXISTS pautas (
    tema TEXT PRIMARY KEY CHECK (tema IN ('sena', 'cancelacion', 'cambios', 'llegadas_tarde', 'otra')),
    texto TEXT NOT NULL,
    actualizado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS horario (
    dia_semana INTEGER PRIMARY KEY CHECK (dia_semana BETWEEN 0 AND 6),
    desde TEXT NOT NULL,
    hasta TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS turnos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    clienta_id INTEGER NOT NULL REFERENCES clientas (id),
    servicio_id INTEGER NOT NULL REFERENCES servicios (id),
    inicio TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'pendiente'
        CHECK (estado IN ('pendiente', 'confirmado', 'movido', 'cancelado', 'ausente')),
    sena TEXT NOT NULL DEFAULT 'pendiente' CHECK (sena IN ('pendiente', 'recibida')),
    confirmo_clienta INTEGER NOT NULL DEFAULT 0 CHECK (confirmo_clienta IN (0, 1)),
    creado_por TEXT NOT NULL,
    creado TEXT NOT NULL,
    actualizado TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_turnos_inicio ON turnos (inicio);
""" + _TABLA_APROBACIONES.format(nombre="aprobaciones") + """CREATE INDEX IF NOT EXISTS idx_aprobaciones_estado ON aprobaciones (estado);
CREATE TABLE IF NOT EXISTS bloqueos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    desde TEXT,
    hasta TEXT,
    motivo TEXT NOT NULL DEFAULT '',
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    creado_por TEXT NOT NULL,
    creado TEXT NOT NULL,
    actualizado TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_bloqueos_fecha ON bloqueos (fecha);
CREATE TABLE IF NOT EXISTS novedades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    texto TEXT NOT NULL,
    aprobacion_id INTEGER REFERENCES aprobaciones (id),
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    publicada TEXT NOT NULL,
    actualizado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS borradores_web (
    aprobacion_id INTEGER PRIMARY KEY REFERENCES aprobaciones (id),
    clase TEXT NOT NULL DEFAULT 'novedad' CHECK (clase IN ('novedad', 'promo')),
    vence TEXT
);
""" + _TABLA_PIEZAS.format(nombre="piezas_contenido") + """
CREATE INDEX IF NOT EXISTS idx_piezas_fecha ON piezas_contenido (fecha);
CREATE TABLE IF NOT EXISTS usuarios (
    usuario TEXT PRIMARY KEY,
    contrasena_hash TEXT NOT NULL,
    rol TEXT NOT NULL DEFAULT 'admin' CHECK (rol IN ('admin')),
    creado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS credenciales (
    nombre TEXT PRIMARY KEY,
    valor_cifrado TEXT NOT NULL,
    actualizada TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS crons_corridas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cron_id TEXT NOT NULL,
    fecha TEXT NOT NULL,
    turno_del_dia TEXT NOT NULL,
    a_mano INTEGER NOT NULL DEFAULT 0 CHECK (a_mano IN (0, 1)),
    estado TEXT NOT NULL CHECK (estado IN ('ok', 'salteado', 'error')),
    resumen TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_crons_corridas ON crons_corridas (cron_id, turno_del_dia);
CREATE TABLE IF NOT EXISTS ajustes (
    clave TEXT PRIMARY KEY,
    valor TEXT NOT NULL,
    actualizado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS gift_cards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    token TEXT NOT NULL UNIQUE,
    de_nombre TEXT NOT NULL,
    para_nombre TEXT NOT NULL,
    mensaje TEXT NOT NULL DEFAULT '',
    opcion TEXT NOT NULL,
    monto INTEGER NOT NULL CHECK (monto > 0),
    contacto TEXT NOT NULL,
    modo TEXT NOT NULL CHECK (modo IN ('prueba', 'real')),
    vigencia_meses INTEGER NOT NULL,
    estado TEXT NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente', 'pagada', 'canjeada', 'vencida')),
    mp_preferencia TEXT NOT NULL DEFAULT '',
    mp_pago_id TEXT UNIQUE,
    mp_estado TEXT NOT NULL DEFAULT '',
    creada TEXT NOT NULL,
    pagada TEXT,
    vence TEXT,
    canjeada TEXT
);
CREATE INDEX IF NOT EXISTS idx_gift_cards_estado ON gift_cards (estado);
CREATE TABLE IF NOT EXISTS actividad (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    actor TEXT NOT NULL,
    accion TEXT NOT NULL,
    referencia TEXT NOT NULL DEFAULT ''
);
"""


class AlmacenError(Exception):
    pass


class PermisoDenegado(AlmacenError):
    """Algo que solo puede hacer Antonela lo intentó otro."""


class ClientaRepetida(AlmacenError):
    pass


def _ahora():
    return datetime.now().isoformat(timespec="seconds")


def _solo_antonela(actor, que):
    if actor != ANTONELA:
        raise PermisoDenegado("Solo Antonela puede %s." % que)


def clave_telefono(telefono):
    """Teléfono sin espacios ni signos, para no cargar dos veces a la misma clienta.
    SUPUESTO (lo afina el agente de Datos, UJ-2): se sacan 54, 9 y 0 adelante y se
    usan los últimos 10 números."""
    d = re.sub(r"\D", "", telefono or "")
    for prefijo in ("549", "54", "0"):
        if d.startswith(prefijo) and len(d) > 10:
            d = d[len(prefijo):]
    return d[-10:]


def crear_almacen(config, ruta=None):
    st = config.get("storage", {})
    proveedor = st.get("provider", "local")
    if proveedor == "local":
        return AlmacenLocal(ruta or data_dir() / st.get("archivo_local", "local.db"))
    if proveedor == "supabase":
        raise AlmacenError("La conexión con Supabase todavía no está construida (tarea IT-4). "
                           "Por ahora dejá storage.provider en 'local'.")
    raise AlmacenError("Tipo de base desconocido: %s" % proveedor)


class AlmacenLocal:
    nombre = "local"

    def __init__(self, ruta):
        ruta = Path(ruta)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        # La API usa la base desde varios hilos, de a uno por vez (ver api.py, candado).
        self.db = sqlite3.connect(str(ruta), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(ESQUEMA)
        # Bases creadas antes de que existiera la columna `tipo` en aprobaciones.
        columnas = [f[1] for f in self.db.execute("PRAGMA table_info(aprobaciones)").fetchall()]
        if "tipo" not in columnas:
            self.db.execute("ALTER TABLE aprobaciones ADD COLUMN tipo TEXT NOT NULL DEFAULT 'mensaje'"
                            " CHECK (tipo IN ('mensaje', 'web'))")
        self._sumar_tipo_instagram()
        self._ampliar_piezas_contenido()
        columnas = [f[1] for f in self.db.execute("PRAGMA table_info(novedades)").fetchall()]
        if "clase" not in columnas:
            self.db.execute("ALTER TABLE novedades ADD COLUMN clase TEXT NOT NULL DEFAULT 'novedad'"
                            " CHECK (clase IN ('novedad', 'promo'))")
        if "vence" not in columnas:
            self.db.execute("ALTER TABLE novedades ADD COLUMN vence TEXT")
        self.db.commit()

    def _sumar_tipo_instagram(self):
        """Bases creadas antes de UJ-7: la cola no aceptaba el tipo "instagram".
        SQLite no deja cambiar un CHECK: se copia la tabla tal cual a una nueva (no se pierde nada)."""
        sql = self.db.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'aprobaciones'").fetchone()[0]
        if "'instagram'" in sql:
            return
        self.db.commit()
        self.db.execute("PRAGMA foreign_keys = OFF")
        try:
            self.db.executescript(
                "BEGIN;" + _TABLA_APROBACIONES.format(nombre="aprobaciones_nueva")
                + "INSERT INTO aprobaciones_nueva (%s) SELECT %s FROM aprobaciones;" % (_COLUMNAS_APROBACIONES, _COLUMNAS_APROBACIONES)
                + "DROP TABLE aprobaciones; ALTER TABLE aprobaciones_nueva RENAME TO aprobaciones;"
                + "CREATE INDEX IF NOT EXISTS idx_aprobaciones_estado ON aprobaciones (estado); COMMIT;")
        finally:
            self.db.execute("PRAGMA foreign_keys = ON")

    def _ampliar_piezas_contenido(self):
        """Bases creadas antes de UJ-17: la tabla de piezas solo aceptaba carrusel y reel, y no tenía `datos`.
        Igual que con la cola: se copia la tabla tal cual a una nueva (no se pierde nada)."""
        sql = self.db.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'piezas_contenido'").fetchone()[0]
        if "'video_hablado'" in sql:
            return
        self.db.commit()
        self.db.execute("PRAGMA foreign_keys = OFF")
        try:
            self.db.executescript(
                "BEGIN;" + _TABLA_PIEZAS.format(nombre="piezas_nueva")
                + "INSERT INTO piezas_nueva (%s) SELECT %s FROM piezas_contenido;" % (_COLUMNAS_PIEZAS_VIEJAS, _COLUMNAS_PIEZAS_VIEJAS)
                + "DROP TABLE piezas_contenido; ALTER TABLE piezas_nueva RENAME TO piezas_contenido;"
                + "CREATE INDEX IF NOT EXISTS idx_piezas_fecha ON piezas_contenido (fecha); COMMIT;")
        finally:
            self.db.execute("PRAGMA foreign_keys = ON")

    def cerrar(self):
        self.db.close()

    def _uno(self, sql, params=()):
        f = self.db.execute(sql, params).fetchone()
        return dict(f) if f else None

    def _varios(self, sql, params=()):
        return [dict(f) for f in self.db.execute(sql, params).fetchall()]

    # --- clientas (las carga el agente de Datos o Antonela) ---

    def insertar_clienta(self, datos):
        clave = clave_telefono(datos.get("telefono"))
        if not clave:
            raise AlmacenError("La clienta necesita un teléfono.")
        if self.buscar_clienta_por_telefono(datos["telefono"]):
            raise ClientaRepetida("Ya hay una clienta con ese teléfono.")
        campos = {k: datos[k] for k in CAMPOS_CLIENTA if k in datos}
        ahora = _ahora()
        campos.update(telefono_clave=clave, fecha_alta=ahora[:10], creado=ahora, actualizado=ahora)
        cur = self.db.execute("INSERT INTO clientas (%s) VALUES (%s)"
                              % (", ".join(campos), ", ".join("?" for _ in campos)),
                              tuple(campos.values()))
        self.db.commit()
        return cur.lastrowid

    def buscar_clienta_por_telefono(self, telefono):
        clave = clave_telefono(telefono)
        return self._uno("SELECT * FROM clientas WHERE telefono_clave = ?", (clave,)) if clave else None

    def clienta(self, id_):
        return self._uno("SELECT * FROM clientas WHERE id = ?", (id_,))

    def clientas(self, buscar="", limite=200):
        sql, params = "SELECT id, nombre, telefono, origen, fecha_alta, ultima_visita FROM clientas", []
        buscar = (buscar or "").strip()
        if buscar:
            sql += " WHERE nombre LIKE ? OR telefono_clave LIKE ?"
            params += ["%" + buscar + "%", "%" + (clave_telefono(buscar) or buscar) + "%"]
        sql += " ORDER BY nombre LIMIT ?"
        params.append(int(limite))
        return self._varios(sql, params)

    def contar_clientas(self):
        return self.db.execute("SELECT COUNT(*) FROM clientas").fetchone()[0]

    # --- servicios, packs, pautas y horario (los precios y pautas los carga Antonela) ---

    def insertar_servicio(self, datos, actor):
        _solo_antonela(actor, "cargar precios y servicios")
        campos = {k: datos[k] for k in CAMPOS_SERVICIO if k in datos}
        ahora = _ahora()
        campos.update(creado=ahora, actualizado=ahora)
        cur = self.db.execute("INSERT INTO servicios (%s) VALUES (%s)"
                              % (", ".join(campos), ", ".join("?" for _ in campos)),
                              tuple(campos.values()))
        self.db.commit()
        return cur.lastrowid

    def servicio_por_nombre(self, nombre):
        return self._uno("SELECT * FROM servicios WHERE nombre = ?", (nombre,))

    def insertar_pack(self, servicio_id, sesiones, descuento_pct, actor):
        _solo_antonela(actor, "cargar packs")
        cur = self.db.execute("INSERT INTO packs (servicio_id, sesiones, descuento_pct) VALUES (?, ?, ?)",
                              (servicio_id, sesiones, descuento_pct))
        self.db.commit()
        return cur.lastrowid

    def guardar_pauta(self, tema, texto, actor):
        _solo_antonela(actor, "escribir las pautas")
        texto = (texto or "").strip()
        if not texto:
            raise AlmacenError("La pauta está vacía.")
        self.db.execute("INSERT INTO pautas (tema, texto, actualizado) VALUES (?, ?, ?)"
                        " ON CONFLICT (tema) DO UPDATE SET texto = excluded.texto, actualizado = excluded.actualizado",
                        (tema, texto, _ahora()))
        self.db.commit()

    def guardar_horario(self, dia_semana, desde, hasta, actor):
        _solo_antonela(actor, "cambiar el horario")
        if not (re.fullmatch(r"\d{2}:\d{2}", desde or "") and re.fullmatch(r"\d{2}:\d{2}", hasta or "")
                and desde < hasta):
            raise AlmacenError("Horario no válido.")
        self.db.execute("INSERT INTO horario (dia_semana, desde, hasta) VALUES (?, ?, ?)"
                        " ON CONFLICT (dia_semana) DO UPDATE SET desde = excluded.desde, hasta = excluded.hasta",
                        (dia_semana, desde, hasta))
        self.db.commit()

    def servicios(self, solo_activos=True):
        sql = "SELECT * FROM servicios" + (" WHERE activo = 1" if solo_activos else "") + " ORDER BY nombre"
        return self._varios(sql)

    def packs(self):
        return self._varios("SELECT * FROM packs WHERE activo = 1 ORDER BY servicio_id, sesiones")

    def pautas(self):
        return {f["tema"]: f["texto"] for f in self._varios("SELECT tema, texto FROM pautas")}

    def horario(self):
        return self._varios("SELECT * FROM horario ORDER BY dia_semana")

    # --- turnos ---

    def crear_turno_pendiente(self, clienta_id, servicio_id, inicio, actor):
        """Lo que puede hacer un agente: dejar un turno PENDIENTE, con seña pendiente.
        Confirmarlo es cosa de Antonela."""
        ahora = _ahora()
        cur = self.db.execute(
            "INSERT INTO turnos (clienta_id, servicio_id, inicio, estado, sena, confirmo_clienta,"
            " creado_por, creado, actualizado) VALUES (?, ?, ?, 'pendiente', 'pendiente', 0, ?, ?, ?)",
            (clienta_id, servicio_id, inicio, actor, ahora, ahora))
        self.db.commit()
        return cur.lastrowid

    def turno(self, id_):
        return self._uno("SELECT * FROM turnos WHERE id = ?", (id_,))

    def cambiar_estado_turno(self, id_, estado, actor, nuevo_inicio=None):
        _solo_antonela(actor, "confirmar, mover o cancelar un turno")
        if estado not in ESTADOS_TURNO or estado == "pendiente":
            raise AlmacenError("Estado de turno no válido: %s" % estado)
        if not self.turno(id_):
            raise AlmacenError("No existe ese turno.")
        if estado == "movido":
            if not nuevo_inicio:
                raise AlmacenError("Para mover un turno hace falta la nueva fecha y hora.")
            self.db.execute("UPDATE turnos SET estado = ?, inicio = ?, actualizado = ? WHERE id = ?",
                            (estado, nuevo_inicio, _ahora(), id_))
        else:
            self.db.execute("UPDATE turnos SET estado = ?, actualizado = ? WHERE id = ?",
                            (estado, _ahora(), id_))
        self.db.commit()

    def marcar_sena_recibida(self, id_, actor):
        _solo_antonela(actor, "marcar una seña como recibida")
        if not self.turno(id_):
            raise AlmacenError("No existe ese turno.")
        self.db.execute("UPDATE turnos SET sena = 'recibida', actualizado = ? WHERE id = ?",
                        (_ahora(), id_))
        self.db.commit()

    def marcar_confirmo_clienta(self, id_):
        """La clienta respondió que viene (lo anota Recordatorios). No cambia el estado del turno."""
        if not self.turno(id_):
            raise AlmacenError("No existe ese turno.")
        self.db.execute("UPDATE turnos SET confirmo_clienta = 1, actualizado = ? WHERE id = ?",
                        (_ahora(), id_))
        self.db.commit()

    def turnos_del_dia(self, fecha):
        """Turnos de un día ('YYYY-MM-DD') que siguen en pie (sin cancelados ni ausentes)."""
        return self._varios(
            "SELECT t.*, c.nombre AS clienta_nombre FROM turnos t JOIN clientas c ON c.id = t.clienta_id"
            " WHERE substr(t.inicio, 1, 10) = ? AND t.estado NOT IN ('cancelado', 'ausente')"
            " ORDER BY t.inicio", (fecha,))

    def contar_senas_pendientes(self, desde):
        """Turnos en pie desde una fecha que todavía no tienen la seña."""
        return self.db.execute(
            "SELECT COUNT(*) FROM turnos WHERE sena = 'pendiente' AND substr(inicio, 1, 10) >= ?"
            " AND estado NOT IN ('cancelado', 'ausente')", (desde,)).fetchone()[0]

    # --- aprobaciones (las reglas de uso están en approvals.py) ---

    def insertar_aprobacion(self, agente, borrador, clienta_id=None, tipo="mensaje"):
        cur = self.db.execute(
            "INSERT INTO aprobaciones (agente, clienta_id, tipo, borrador, estado, creado)"
            " VALUES (?, ?, ?, ?, 'esperando', ?)", (agente, clienta_id, tipo, borrador, _ahora()))
        self.db.commit()
        return cur.lastrowid

    def aprobacion(self, id_):
        return self._uno("SELECT * FROM aprobaciones WHERE id = ?", (id_,))

    def aprobaciones(self, estado="esperando"):
        return self._varios("SELECT * FROM aprobaciones WHERE estado = ? ORDER BY id", (estado,))

    def ultimas_aprobadas(self, tipo, limite=5):
        """Las últimas aprobadas de un tipo (la más nueva primero). Para ver el contenido ya aprobado."""
        return self._varios("SELECT * FROM aprobaciones WHERE estado = 'aprobado' AND tipo = ?"
                            " ORDER BY decidido DESC, id DESC LIMIT ?", (tipo, int(limite)))

    def contar_aprobaciones(self, estado="esperando", tipo=None):
        if tipo:
            return self.db.execute("SELECT COUNT(*) FROM aprobaciones WHERE estado = ? AND tipo = ?",
                                   (estado, tipo)).fetchone()[0]
        return self.db.execute("SELECT COUNT(*) FROM aprobaciones WHERE estado = ?",
                               (estado,)).fetchone()[0]

    def decidir_aprobacion(self, id_, estado, actor, texto_final=None):
        _solo_antonela(actor, "aprobar o descartar un mensaje")
        if estado not in ("aprobado", "descartado"):
            raise AlmacenError("Decisión no válida: %s" % estado)
        cur = self.db.execute(
            "UPDATE aprobaciones SET estado = ?, texto_final = ?, decidido = ?, decidido_por = ?"
            " WHERE id = ? AND estado = 'esperando'",
            (estado, texto_final, _ahora(), actor, id_))
        self.db.commit()
        return cur.rowcount == 1

    # --- horarios cerrados (solo Antonela; nunca tocan los turnos ya dados) ---

    def cerrar_horario(self, fecha, desde, hasta, actor, motivo=""):
        """Cierra un día ('YYYY-MM-DD') entero (desde/hasta None) o una franja 'HH:MM'."""
        _solo_antonela(actor, "cerrar horarios")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha or ""):
            raise AlmacenError("Fecha no válida.")
        if (desde is None) != (hasta is None) or (desde is not None and not (
                re.fullmatch(r"\d{2}:\d{2}", desde) and re.fullmatch(r"\d{2}:\d{2}", hasta) and desde < hasta)):
            raise AlmacenError("Franja horaria no válida.")
        ahora = _ahora()
        cur = self.db.execute("INSERT INTO bloqueos (fecha, desde, hasta, motivo, activo, creado_por, creado, actualizado)"
                              " VALUES (?, ?, ?, ?, 1, ?, ?, ?)", (fecha, desde, hasta, motivo[:200], actor, ahora, ahora))
        self.db.commit()
        return cur.lastrowid

    def abrir_horarios_del_dia(self, fecha, actor):
        """Vuelve a abrir un día: los cierres quedan guardados pero inactivos (no se borra nada)."""
        _solo_antonela(actor, "volver a abrir horarios")
        cur = self.db.execute("UPDATE bloqueos SET activo = 0, actualizado = ? WHERE fecha = ? AND activo = 1",
                              (_ahora(), fecha))
        self.db.commit()
        return cur.rowcount

    def abrir_cierre(self, id_, actor):
        _solo_antonela(actor, "volver a abrir horarios")
        cur = self.db.execute("UPDATE bloqueos SET activo = 0, actualizado = ? WHERE id = ? AND activo = 1", (_ahora(), id_))
        self.db.commit()
        return cur.rowcount == 1

    def cierres(self, desde_fecha, hasta_fecha=None):
        sql, params = "SELECT * FROM bloqueos WHERE activo = 1 AND fecha >= ?", [desde_fecha]
        if hasta_fecha:
            sql += " AND fecha <= ?"
            params.append(hasta_fecha)
        return self._varios(sql + " ORDER BY fecha, desde", params)

    # --- novedades de la web (salen solo después del OK de Antonela) ---

    def guardar_datos_web(self, aprobacion_id, clase, vence=None):
        """Qué es un borrador para la web (novedad o promo) y hasta cuándo vale."""
        if clase not in ("novedad", "promo") or (vence and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", vence)):
            raise AlmacenError("Borrador para la web no válido.")
        self.db.execute("INSERT OR REPLACE INTO borradores_web (aprobacion_id, clase, vence) VALUES (?, ?, ?)",
                        (aprobacion_id, clase, vence))
        self.db.commit()

    def datos_web(self, aprobacion_id):
        return self._uno("SELECT * FROM borradores_web WHERE aprobacion_id = ?", (aprobacion_id,)) or \
            {"aprobacion_id": aprobacion_id, "clase": "novedad", "vence": None}

    def publicar_novedad(self, texto, aprobacion_id, clase="novedad", vence=None):
        ahora = _ahora()
        cur = self.db.execute("INSERT INTO novedades (texto, aprobacion_id, clase, vence, activo, publicada, actualizado)"
                              " VALUES (?, ?, ?, ?, 1, ?, ?)", (texto, aprobacion_id, clase, vence, ahora, ahora))
        self.db.commit()
        return cur.lastrowid

    def novedades(self, solo_activas=True, limite=10, clase=None, vigentes_desde=None):
        """Novedades y promos. `vigentes_desde` ('YYYY-MM-DD') deja afuera las promos vencidas."""
        sql, params = "SELECT * FROM novedades WHERE 1 = 1", []
        if solo_activas:
            sql += " AND activo = 1"
        if clase:
            sql += " AND clase = ?"
            params.append(clase)
        if vigentes_desde:
            sql += " AND (vence IS NULL OR vence >= ?)"
            params.append(vigentes_desde)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(int(limite))
        return self._varios(sql, params)

    def sacar_novedad(self, id_, actor):
        _solo_antonela(actor, "sacar una novedad de la web")
        cur = self.db.execute("UPDATE novedades SET activo = 0, actualizado = ? WHERE id = ? AND activo = 1", (_ahora(), id_))
        self.db.commit()
        return cur.rowcount == 1

    # --- piezas de contenido para Instagram (UJ-7): lo que propuso el equipo, para no repetir ---

    def guardar_pieza(self, fecha, tema, titulo, pilar, molde, formato, origen, aprobacion_id, datos=None):
        cur = self.db.execute(
            "INSERT INTO piezas_contenido (fecha, tema, titulo, pilar, molde, formato, origen, aprobacion_id, creado, datos)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (fecha, tema, titulo, pilar, molde, formato, origen, aprobacion_id, _ahora(),
             json.dumps(datos or {}, ensure_ascii=False)))
        self.db.commit()
        return cur.lastrowid

    def pieza_de_aprobacion(self, aprobacion_id):
        """La pieza que está detrás de una aprobación de Instagram, con sus `datos` (placas y foto) ya leídos."""
        f = self._uno("SELECT p.*, a.estado AS estado FROM piezas_contenido p"
                      " JOIN aprobaciones a ON a.id = p.aprobacion_id"
                      " WHERE p.aprobacion_id = ? AND a.tipo = 'instagram' ORDER BY p.id DESC LIMIT 1", (int(aprobacion_id),))
        if f:
            try:
                f["datos"] = json.loads(f["datos"] or "{}")
            except ValueError:
                f["datos"] = {}
        return f

    def piezas(self, limite=60, fecha=None):
        """Las últimas piezas (la más nueva primero), con el estado de su aprobación."""
        sql, params = ("SELECT p.*, a.estado AS estado FROM piezas_contenido p"
                       " LEFT JOIN aprobaciones a ON a.id = p.aprobacion_id"), []
        if fecha:
            sql += " WHERE p.fecha = ?"
            params.append(fecha)
        sql += " ORDER BY p.id DESC LIMIT ?"
        params.append(int(limite))
        return self._varios(sql, params)

    # --- usuarios del panel (solo Antonela, rol admin) y claves cifradas (nivel 3) ---

    def guardar_usuario(self, usuario, contrasena_hash):
        self.db.execute("INSERT INTO usuarios (usuario, contrasena_hash, rol, creado) VALUES (?, ?, 'admin', ?)"
                        " ON CONFLICT (usuario) DO UPDATE SET contrasena_hash = excluded.contrasena_hash",
                        (usuario, contrasena_hash, _ahora()))
        self.db.commit()

    def usuario(self, usuario):
        return self._uno("SELECT * FROM usuarios WHERE usuario = ?", (usuario,))

    def guardar_credencial(self, nombre, valor_cifrado, actor):
        _solo_antonela(actor, "cargar claves")
        self.db.execute("INSERT INTO credenciales (nombre, valor_cifrado, actualizada) VALUES (?, ?, ?)"
                        " ON CONFLICT (nombre) DO UPDATE SET valor_cifrado = excluded.valor_cifrado,"
                        " actualizada = excluded.actualizada", (nombre, valor_cifrado, _ahora()))
        self.db.commit()

    def credencial_cifrada(self, nombre):
        f = self._uno("SELECT valor_cifrado FROM credenciales WHERE nombre = ?", (nombre,))
        return f["valor_cifrado"] if f else None

    def credenciales_cargadas(self):
        return {f["nombre"]: f["actualizada"] for f in self._varios("SELECT nombre, actualizada FROM credenciales")}

    # --- corridas de las tareas automáticas (crons) ---

    def registrar_corrida(self, cron_id, turno_del_dia, estado, resumen="", a_mano=False):
        self.db.execute("INSERT INTO crons_corridas (cron_id, fecha, turno_del_dia, a_mano, estado, resumen)"
                        " VALUES (?, ?, ?, ?, ?, ?)",
                        (cron_id, _ahora(), turno_del_dia, 1 if a_mano else 0, estado, resumen))
        self.db.commit()

    def ya_corrio(self, cron_id, turno_del_dia):
        """True si la tarea ya corrió sola (no a mano) en ese día y hora ('YYYY-MM-DD HH:MM')."""
        return self.db.execute("SELECT 1 FROM crons_corridas WHERE cron_id = ? AND turno_del_dia = ?"
                               " AND a_mano = 0", (cron_id, turno_del_dia)).fetchone() is not None

    def corridas(self, limite=30):
        return self._varios("SELECT * FROM crons_corridas ORDER BY id DESC LIMIT ?", (int(limite),))

    # --- ajustes que carga Antonela desde el panel (por ahora: valores de la gift card) ---

    def guardar_ajuste(self, clave, valor, actor):
        _solo_antonela(actor, "cambiar los ajustes")
        self.db.execute("INSERT INTO ajustes (clave, valor, actualizado) VALUES (?, ?, ?)"
                        " ON CONFLICT (clave) DO UPDATE SET valor = excluded.valor, actualizado = excluded.actualizado",
                        (clave, json.dumps(valor, ensure_ascii=False), _ahora()))
        self.db.commit()

    def ajuste(self, clave):
        f = self._uno("SELECT valor FROM ajustes WHERE clave = ?", (clave,))
        return json.loads(f["valor"]) if f else None

    # --- gift cards (DEC-12): se pagan en Mercado Pago; acá no hay nada para devolver ni mover plata ---

    def insertar_gift_card(self, d):
        cur = self.db.execute(
            "INSERT INTO gift_cards (codigo, token, de_nombre, para_nombre, mensaje, opcion, monto, contacto, modo,"
            " vigencia_meses, creada) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (d["codigo"], d["token"], d["de_nombre"], d["para_nombre"], d["mensaje"], d["opcion"], int(d["monto"]),
             d["contacto"], d["modo"], int(d["vigencia_meses"]), _ahora()))
        self.db.commit()
        return cur.lastrowid

    def guardar_preferencia_gift_card(self, id_, preferencia):
        self.db.execute("UPDATE gift_cards SET mp_preferencia = ? WHERE id = ?", (preferencia, id_))
        self.db.commit()

    def _vencer_gift_cards(self):
        self.db.execute("UPDATE gift_cards SET estado = 'vencida' WHERE estado = 'pagada' AND vence < ?",
                        (datetime.now().date().isoformat(),))
        self.db.commit()

    def gift_card(self, id_):
        self._vencer_gift_cards()
        return self._uno("SELECT * FROM gift_cards WHERE id = ?", (id_,))

    def gift_card_por_codigo(self, codigo):
        return self._uno("SELECT * FROM gift_cards WHERE codigo = ?", (codigo,))

    def gift_card_por_token(self, token):
        self._vencer_gift_cards()
        return self._uno("SELECT * FROM gift_cards WHERE token = ?", (token,))

    def gift_card_por_pago(self, pago_id):
        return self._uno("SELECT * FROM gift_cards WHERE mp_pago_id = ?", (pago_id,))

    def gift_cards(self, limite=100):
        self._vencer_gift_cards()
        return self._varios("SELECT id, codigo, de_nombre, para_nombre, mensaje, opcion, monto, contacto, modo, estado,"
                            " mp_estado, creada, pagada, vence, canjeada FROM gift_cards ORDER BY id DESC LIMIT ?",
                            (int(limite),))

    def anotar_pago_no_aprobado(self, id_, estado_mp):
        self.db.execute("UPDATE gift_cards SET mp_estado = ? WHERE id = ? AND estado = 'pendiente'", (estado_mp, id_))
        self.db.commit()

    def marcar_gift_card_pagada(self, id_, pago_id, vence):
        """Solo la llama la verificación contra Mercado Pago. Una sola vez por gift card y por pago."""
        cur = self.db.execute("UPDATE gift_cards SET estado = 'pagada', mp_pago_id = ?, mp_estado = 'approved',"
                              " pagada = ?, vence = ? WHERE id = ? AND estado = 'pendiente'",
                              (pago_id, _ahora(), vence, id_))
        self.db.commit()
        return cur.rowcount == 1

    def canjear_gift_card(self, id_, actor):
        _solo_antonela(actor, "marcar una gift card como canjeada")
        self._vencer_gift_cards()
        gc = self._uno("SELECT estado FROM gift_cards WHERE id = ?", (id_,))
        if not gc:
            raise AlmacenError("No existe esa gift card.")
        if gc["estado"] != "pagada":
            raise AlmacenError({"pendiente": "Esa gift card todavía no está pagada.",
                                "canjeada": "Esa gift card ya estaba canjeada.",
                                "vencida": "Esa gift card está vencida."}[gc["estado"]])
        self.db.execute("UPDATE gift_cards SET estado = 'canjeada', canjeada = ? WHERE id = ?", (_ahora(), id_))
        self.db.commit()

    # --- actividad (nunca con datos de clientas) ---

    def registrar_actividad(self, actor, accion, referencia=""):
        self.db.execute("INSERT INTO actividad (fecha, actor, accion, referencia) VALUES (?, ?, ?, ?)",
                        (_ahora(), actor, accion, referencia))
        self.db.commit()

    def actividad(self, limite=30, desde=None):
        sql, params = "SELECT fecha, actor, accion, referencia FROM actividad", []
        if desde:
            sql += " WHERE fecha >= ?"
            params.append(desde)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(int(limite))
        return self._varios(sql, params)
