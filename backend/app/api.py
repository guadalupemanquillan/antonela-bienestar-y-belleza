"""API del panel de Antonela (IT-5). Contratos en design/api_contracts.md.

Reglas:
- Todo pide token menos el login. Quien actúa sale del token (siempre "antonela"), nunca del pedido.
- No hay ningún DELETE ni nada que envíe mensajes. Lo único que cobra es la gift card, y lo cobra
  Mercado Pago en su página (DEC-12): acá nunca se ven tarjetas ni se devuelve o mueve plata.
- Los errores no muestran detalles técnicos ni datos.
- La base se usa de a un pedido por vez (candado), porque SQLite es un solo archivo.
"""
import json
import os
import re
import threading
from html import escape
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from .approvals import ColaAprobaciones, YaDecidida
from .auth import AuthError, LimiteIntentos, coincide, crear_token, leer_token, secreto_jwt
from .config import ROOT, load_config, modelo_de
from .credentials import CredencialError, Credenciales
from .crons import AgendaAutomatica, ahora_argentina, cargar_crons, tareas_del_sistema
from .disponibilidad import proximos_dias
from .estetica import cargar_estetica, estetica
from .giftcards import CLAVE_FIRMA, GiftError, MercadoPago, MercadoPagoError, Regalos, firma_valida
from .llm import LLM
from .orchestrator import Orquestador
from .placas import Placas, PlacasError
from .storage import AlmacenError, ClientaRepetida, PermisoDenegado
from .voz import AudioNoValido, MuchosAudios, SinLlave, Voz, VozError, cargar_voz

PANEL = ROOT / "frontend" / "panel"
WEB = ROOT / "frontend" / "web"
FECHA = r"\d{4}-\d{2}-\d{2}"
TEMAS = ("sena", "cancelacion", "cambios", "llegadas_tarde", "otra")


class Fallo(Exception):
    def __init__(self, estado, error, mensaje):
        self.estado, self.error, self.mensaje = estado, error, mensaje


# --- lo que llega en cada pedido (con largo máximo) ---

class Login(BaseModel):
    usuario: str = Field(min_length=1, max_length=60)
    contrasena: str = Field(min_length=1, max_length=200)


class Chat(BaseModel):
    texto: str = Field(min_length=1, max_length=1000)


class Aprobar(BaseModel):
    texto_final: Optional[str] = Field(default=None, max_length=4000)


class EstadoTurno(BaseModel):
    estado: str = Field(pattern=r"^(confirmado|movido|cancelado|ausente)$")
    nuevo_inicio: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$")


class Clienta(BaseModel):
    nombre: str = Field(min_length=1, max_length=120)
    telefono: str = Field(min_length=6, max_length=30)
    origen: str = Field(default="panel", max_length=60)


class Pauta(BaseModel):
    texto: str = Field(min_length=1, max_length=1000)


class Clic(BaseModel):
    donde: str = Field(default="web", pattern=r"^[a-z_]{1,20}$")


class Valor(BaseModel):
    valor: str = Field(min_length=1, max_length=4000)


class CompraRegalo(BaseModel):
    de: str = Field(min_length=1, max_length=60)
    para: str = Field(min_length=1, max_length=60)
    mensaje: str = Field(default="", max_length=200)
    opcion_id: int = Field(ge=1, le=50)
    contacto: str = Field(min_length=6, max_length=120)


class OpcionRegalo(BaseModel):
    tipo: str = Field(pattern=r"^(monto|servicio)$")
    nombre: str = Field(default="", max_length=120)
    monto: int = Field(ge=1000, le=5000000)


class AjustesRegalo(BaseModel):
    opciones: list[OpcionRegalo] = Field(default_factory=list, max_length=12)
    vigencia_meses: Optional[int] = Field(default=None, ge=1, le=24)
    modo: str = Field(default="prueba", pattern=r"^(prueba|real)$")


def crear_app(cfg, almacen, secreto=None, clave_cifrado=None, fabrica_mp=MercadoPago, cfg_voz=None, proveedores_voz=None):
    secreto = secreto or secreto_jwt()
    candado = threading.Lock()
    orq = Orquestador(cfg, LLM(modelo_de(cfg, "orquestador")), almacen)
    cola = ColaAprobaciones(almacen)
    lista_crons = cargar_crons()
    agenda = AgendaAutomatica(lista_crons, almacen, tareas_del_sistema(orq))
    salas = cargar_estetica()
    credenciales = Credenciales(almacen, clave_cifrado)
    regalos = Regalos(almacen, credenciales, fabrica_mp)
    voz = Voz(cfg_voz or cargar_voz(), lambda nombre: con_base(lambda: credenciales.leer(nombre)), proveedores_voz)
    intentos = LimiteIntentos()
    portador = HTTPBearer(auto_error=False)
    placas, dibujando, dibujadas = Placas(), threading.Lock(), {}   # placas del carrusel (UJ-17)

    app = FastAPI(title="Panel de Antonela", docs_url=None, redoc_url=None, openapi_url=None)

    @app.exception_handler(Fallo)
    async def _fallo(_, e):
        return JSONResponse({"error": e.error, "message": e.mensaje}, status_code=e.estado)

    @app.exception_handler(Exception)
    async def _inesperado(_, e):
        return JSONResponse({"error": "interno", "message": "Algo falló. No se perdió nada. Probá de nuevo."},
                            status_code=500)

    def sitio_prueba():
        """Link de prueba (por ejemplo en Render): que Google no lo guarde."""
        return os.environ.get("SITIO_PRUEBA", "") == "1"

    @app.middleware("http")
    async def _cabeceras(request, call_next):
        r = await call_next(request)
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["X-Frame-Options"] = "DENY"
        r.headers["Referrer-Policy"] = "no-referrer"
        r.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src https://fonts.gstatic.com; script-src 'self'; frame-ancestors 'none'")
        if request.url.path.startswith("/api/"):
            r.headers["Cache-Control"] = "no-store"
        if sitio_prueba():
            r.headers["X-Robots-Tag"] = "noindex, nofollow"
        return r

    def antonela(cred: HTTPAuthorizationCredentials = Depends(portador)):
        if cred is None:
            raise Fallo(401, "sin_login", "Tenés que entrar con tu usuario.")
        try:
            return leer_token(cred.credentials, secreto)
        except AuthError:
            raise Fallo(401, "sin_login", "Tu sesión venció. Entrá de nuevo.")

    def con_base(funcion):
        """Corre `funcion` con la base, de a uno por vez, y traduce los errores a palabras simples."""
        with candado:
            try:
                return funcion()
            except PermisoDenegado as e:
                raise Fallo(403, "sin_permiso", str(e))
            except (YaDecidida, ClientaRepetida) as e:
                raise Fallo(409, "repetido", str(e))
            except (AlmacenError, CredencialError, GiftError) as e:
                raise Fallo(400, "no_valido", str(e))
            except MercadoPagoError:
                raise Fallo(502, "mercadopago", "Mercado Pago no respondió. Probá de nuevo en un rato.")

    # --- login ---

    @app.post("/api/v1/auth/login")
    def login(datos: Login, request: Request):
        ip = request.client.host if request.client else "?"
        if intentos.bloqueado(ip):
            raise Fallo(429, "muchos_intentos", "Muchos intentos. Esperá un minuto y probá de nuevo.")
        u = con_base(lambda: almacen.usuario(datos.usuario))
        if not u or not coincide(datos.contrasena, u["contrasena_hash"]):
            intentos.fallo(ip)
            raise Fallo(401, "credenciales", "Usuario o contraseña incorrectos.")
        intentos.limpiar(ip)
        token, vence = crear_token(u["usuario"], u["rol"], secreto)
        return {"token": token, "vence": vence.isoformat()}

    # --- Orquestador ---

    @app.post("/api/v1/chat")
    def chat(datos: Chat, actor=Depends(antonela)):
        agente, respuesta = con_base(lambda: orq.atender(datos.texto))
        nombre = cfg["agents"].get(agente, {}).get("nombre_visible") if agente else None
        return {"agente": agente, "nombre_agente": nombre, "respuesta": respuesta}

    # --- voz a texto (micrófono del chat). El audio no se guarda: se pasa a texto y se descarta ---

    @app.get("/api/v1/voz")
    def estado_voz(actor=Depends(antonela)):
        return voz.estado()

    @app.post("/api/v1/voz/texto")
    async def voz_a_texto(request: Request, actor=Depends(antonela)):
        tope = voz.cfg.get("max_bytes", 2000000)
        largo = request.headers.get("content-length", "")
        if largo.isdigit() and int(largo) > tope:
            raise Fallo(413, "audio_largo", "El audio es muy largo. Probá con un mensaje de menos de un minuto.")
        partes, total = [], 0
        async for trozo in request.stream():
            total += len(trozo)
            if total > tope:
                raise Fallo(413, "audio_largo", "El audio es muy largo. Probá con un mensaje de menos de un minuto.")
            partes.append(trozo)
        audio = b"".join(partes)
        del partes
        try:
            texto = await run_in_threadpool(voz.a_texto, audio, request.headers.get("content-type", ""))
        except AudioNoValido as e:
            raise Fallo(400, "audio_no_valido", str(e))
        except SinLlave:
            raise Fallo(409, "voz_sin_conectar", "Falta conectar la voz: cargá la llave en Más → Claves. "
                                                 "Mientras tanto podés usar el micrófono del teclado.")
        except MuchosAudios:
            raise Fallo(429, "muchos_audios", "Mandaste muchos audios seguidos. Esperá un rato o escribilo.")
        except VozError:
            raise Fallo(502, "voz", "No pude pasar el audio a texto. Probá de nuevo o escribilo.")
        finally:
            del audio
        if not texto:
            raise Fallo(422, "sin_texto", "No te escuché bien. Probá de nuevo, más cerca del celu.")
        return {"texto": texto}

    @app.get("/api/v1/reporte")
    def reporte(actor=Depends(antonela)):
        def hacer():
            d = orq.datos_reporte()
            return dict(d, texto=orq.armar_reporte(datos=d))
        return con_base(hacer)

    # --- aprobaciones ---

    @app.get("/api/v1/aprobaciones")
    def aprobaciones(actor=Depends(antonela)):
        def hacer():
            filas = cola.esperando()
            for f in filas:
                c = almacen.clienta(f["clienta_id"]) if f["clienta_id"] else None
                f["clienta"] = {"id": c["id"], "nombre": c["nombre"]} if c else None
                f["nombre_agente"] = cfg["agents"].get(f["agente"], {}).get("nombre_visible", f["agente"])
            return filas
        return con_base(hacer)

    @app.get("/api/v1/instagram/aprobadas")
    def instagram_aprobadas(actor=Depends(antonela)):
        """Lo último que Antonela aprobó para Instagram, para copiarlo y armarlo en Canva (no publica nada)."""
        def hacer():
            return [{"id": f["id"], "texto": f["texto_final"] or f["borrador"], "decidido": f["decidido"]}
                    for f in almacen.ultimas_aprobadas("instagram", 9)]
        return con_base(hacer)

    # --- placas del carrusel como imágenes (UJ-17): solo con login, sin datos de clientas ---

    def pieza_con_placas(id_):
        p = con_base(lambda: almacen.pieza_de_aprobacion(id_))
        if not p:
            raise Fallo(404, "no_existe", "No encontré esa publicación.")
        return p

    @app.get("/api/v1/contenido/{id_}")
    def ver_contenido(id_: int, actor=Depends(antonela)):
        """Qué tiene para mostrar una publicación de Instagram: las placas (carrusel) y la foto sugerida."""
        p = pieza_con_placas(id_)
        foto = p["datos"].get("foto")
        return {"formato": p["formato"], "titulo": p["titulo"],
                "placas": [{"n": i, "titulo": x["titulo"]} for i, x in enumerate(p["datos"].get("placas") or [], 1)],
                "foto": "/web/fotos/%s.jpg" % foto if foto and placas.ruta_foto(foto) else None}

    @app.get("/api/v1/contenido/{id_}/placas/{n}")
    def ver_placa(id_: int, n: int, actor=Depends(antonela)):
        spec = pieza_con_placas(id_)["datos"].get("placas") or []
        if not 1 <= n <= len(spec):
            raise Fallo(404, "no_existe", "Esa placa no existe.")
        clave = (id_, n, json.dumps(spec, sort_keys=True))
        with dibujando:
            png = dibujadas.get(clave)
            if png is None:
                try:
                    png = placas.dibujar(spec, n)
                except PlacasError as e:
                    raise Fallo(500, "placas", str(e))
                if len(dibujadas) >= 40:
                    dibujadas.pop(next(iter(dibujadas)))
                dibujadas[clave] = png
        return Response(png, media_type="image/png", headers={
            "Content-Disposition": 'inline; filename="placa-%d.png"' % n, "Cache-Control": "private, no-store"})

    @app.post("/api/v1/aprobaciones/{id_}/aprobar")
    def aprobar(id_: int, datos: Aprobar, actor=Depends(antonela)):
        con_base(lambda: cola.aprobar(id_, actor, datos.texto_final))
        return {"id": id_, "estado": "aprobado"}

    @app.post("/api/v1/aprobaciones/{id_}/descartar")
    def descartar(id_: int, actor=Depends(antonela)):
        con_base(lambda: cola.descartar(id_, actor))
        return {"id": id_, "estado": "descartado"}

    # --- turnos (solo Antonela los cambia) ---

    @app.get("/api/v1/turnos")
    def turnos(dia: str, actor=Depends(antonela)):
        if not re.fullmatch(FECHA, dia):
            raise Fallo(400, "no_valido", "Fecha no válida.")
        return con_base(lambda: almacen.turnos_del_dia(dia))

    @app.post("/api/v1/turnos/{id_}/estado")
    def estado_turno(id_: int, datos: EstadoTurno, actor=Depends(antonela)):
        def hacer():
            almacen.cambiar_estado_turno(id_, datos.estado, actor, datos.nuevo_inicio)
            almacen.registrar_actividad(actor, "cambió un turno a %s" % datos.estado, "turno #%d" % id_)
        con_base(hacer)
        return {"id": id_, "estado": datos.estado}

    @app.post("/api/v1/turnos/{id_}/sena")
    def sena(id_: int, actor=Depends(antonela)):
        def hacer():
            almacen.marcar_sena_recibida(id_, actor)
            almacen.registrar_actividad(actor, "marcó la seña recibida", "turno #%d" % id_)
        con_base(hacer)
        return {"id": id_, "sena": "recibida"}

    # --- clientas ---

    @app.get("/api/v1/clientas")
    def clientas(buscar: str = "", actor=Depends(antonela)):
        return con_base(lambda: almacen.clientas(buscar[:60]))

    @app.post("/api/v1/clientas")
    def nueva_clienta(datos: Clienta, actor=Depends(antonela)):
        def hacer():
            id_ = almacen.insertar_clienta(datos.model_dump())
            almacen.registrar_actividad(actor, "cargó una clienta", "clienta #%d" % id_)
            return {"id": id_}
        return con_base(hacer)

    # --- negocio: servicios, packs, pautas, horario ---

    @app.get("/api/v1/negocio")
    def negocio(actor=Depends(antonela)):
        return con_base(lambda: {"servicios": almacen.servicios(), "packs": almacen.packs(),
                                 "pautas": almacen.pautas(), "horario": almacen.horario()})

    @app.put("/api/v1/pautas/{tema}")
    def pauta(tema: str, datos: Pauta, actor=Depends(antonela)):
        if tema not in TEMAS:
            raise Fallo(404, "no_existe", "No existe esa pauta.")

        def hacer():
            almacen.guardar_pauta(tema, datos.texto, actor)
            almacen.registrar_actividad(actor, "cambió una pauta", tema)
        con_base(hacer)
        return {"tema": tema}

    # --- claves (nivel 3): nunca se devuelve el valor ---

    @app.get("/api/v1/credenciales")
    def ver_credenciales(actor=Depends(antonela)):
        return con_base(credenciales.estado)

    @app.put("/api/v1/credenciales/{nombre}")
    def cargar_credencial(nombre: str, datos: Valor, actor=Depends(antonela)):
        con_base(lambda: credenciales.guardar(nombre, datos.valor, actor))
        return {"nombre": nombre, "cargada": True}

    # --- gift cards (DEC-12): Antonela carga valores, ve las vendidas y marca las canjeadas ---

    @app.get("/api/v1/giftcards")
    def ver_giftcards(actor=Depends(antonela)):
        return con_base(lambda: {"estado": regalos.estado(), "tarjetas": almacen.gift_cards(),
                                 "servicios": [{"nombre": s["nombre"], "precio": s["precio"]} for s in almacen.servicios()]})

    @app.put("/api/v1/giftcards/ajustes")
    def ajustes_giftcards(datos: AjustesRegalo, actor=Depends(antonela)):
        return con_base(lambda: regalos.guardar_ajustes(datos.model_dump(), actor))

    @app.post("/api/v1/giftcards/{id_}/canjear")
    def canjear_giftcard(id_: int, actor=Depends(antonela)):
        def hacer():
            almacen.canjear_gift_card(id_, actor)
            almacen.registrar_actividad(actor, "marcó una gift card como canjeada", "gift card #%d" % id_)
        con_base(hacer)
        return {"id": id_, "estado": "canjeada"}

    # --- actividad y tareas automáticas ---

    @app.get("/api/v1/estetica")
    def ver_estetica(actor=Depends(antonela)):
        """La estética virtual: cada agente en su sala, su estado y lo que hizo hoy (solo lee)."""
        return con_base(lambda: estetica(cfg, almacen, lista_crons, datos=salas))

    @app.get("/api/v1/actividad")
    def actividad(limite: int = 50, actor=Depends(antonela)):
        return con_base(lambda: almacen.actividad(limite=max(1, min(limite, 200))))

    @app.get("/api/v1/crons")
    def crons(actor=Depends(antonela)):
        return con_base(lambda: {"crons": agenda.lista(), "corridas": almacen.corridas(20)})

    @app.post("/api/v1/crons/{id_}/probar")
    def probar_cron(id_: str, actor=Depends(antonela)):
        if id_ not in {c["id"] for c in agenda.lista()}:
            raise Fallo(404, "no_existe", "No existe esa tarea.")
        estado, resumen = con_base(lambda: agenda.correr(id_, a_mano=True))
        return {"id": id_, "estado": estado, "resumen": resumen}

    # --- horarios cerrados y novedades (panel) ---

    @app.get("/api/v1/cierres")
    def ver_cierres(actor=Depends(antonela)):
        return con_base(lambda: almacen.cierres(ahora_argentina().date().isoformat()))

    @app.post("/api/v1/cierres/{id_}/abrir")
    def abrir_cierre(id_: int, actor=Depends(antonela)):
        def hacer():
            if not almacen.abrir_cierre(id_, actor):
                raise Fallo(404, "no_existe", "Ese horario ya estaba abierto.")
            almacen.registrar_actividad(actor, "volvió a abrir horarios (panel)", "cierre #%d" % id_)
        con_base(hacer)
        return {"id": id_, "abierto": True}

    @app.get("/api/v1/novedades")
    def ver_novedades(actor=Depends(antonela)):
        return con_base(lambda: almacen.novedades(limite=30))

    @app.post("/api/v1/novedades/{id_}/sacar")
    def sacar_novedad(id_: int, actor=Depends(antonela)):
        def hacer():
            if not almacen.sacar_novedad(id_, actor):
                raise Fallo(404, "no_existe", "Esa novedad ya no estaba en la web.")
            almacen.registrar_actividad(actor, "sacó una novedad de la web", "novedad #%d" % id_)
        con_base(hacer)
        return {"id": id_, "en_la_web": False}

    # --- lo público, para la página web (sin login, sin datos de clientas) ---

    clics = LimiteIntentos(maximo=10, ventana=60)

    @app.get("/api/v1/publico")
    def publico():
        return con_base(lambda: datos_publicos(almacen))

    @app.post("/api/v1/publico/clic")
    def clic(datos: Clic, request: Request):
        """Cuenta cuántas personas tocan "Pedí tu turno" (sin guardar quién: ni IP ni nada personal)."""
        ip = request.client.host if request.client else "?"
        if not clics.bloqueado(ip):
            clics.fallo(ip)
            con_base(lambda: almacen.registrar_actividad("web", "clic en pedir turno", datos.donde))
        return {"ok": True}

    # --- gift card desde la web (sin login). El monto sale de la lista de Antonela, nunca del navegador ---

    compras = LimiteIntentos(maximo=5, ventana=600)
    avisos = LimiteIntentos(maximo=120, ventana=60)

    def url_publica(request):
        """La dirección pública del sitio, para que Mercado Pago sepa adónde volver y avisar."""
        fija = os.environ.get("SITIO_URL") or os.environ.get("RENDER_EXTERNAL_URL") or contacto_negocio().get("dominio")
        if fija:
            return fija.rstrip("/")
        return str(request.base_url).rstrip("/")

    @app.get("/api/v1/publico/regalo")
    def regalo_publico():
        return con_base(regalos.publico)

    @app.post("/api/v1/publico/regalo")
    def comprar_regalo(datos: CompraRegalo, request: Request):
        ip = request.client.host if request.client else "?"
        if compras.bloqueado(ip):
            raise Fallo(429, "muchos_intentos", "Muchos intentos seguidos. Esperá unos minutos y probá de nuevo.")
        compras.fallo(ip)
        limpio = {k: (v.strip() if isinstance(v, str) else v) for k, v in datos.model_dump().items()}
        if not limpio["de"] or not limpio["para"]:
            raise Fallo(400, "no_valido", "Completá quién la regala y para quién es.")
        return con_base(lambda: regalos.crear(limpio, url_publica(request)))

    @app.get("/api/v1/publico/regalo/{token}")
    def ver_regalo(token: str, pago: str = ""):
        r = con_base(lambda: regalos.ver(token, pago[:20] or None))
        if not r:
            raise Fallo(404, "no_existe", "No encontramos esa gift card.")
        return r

    @app.api_route("/api/v1/mp/aviso", methods=["GET", "POST"])
    async def aviso_mp(request: Request):
        """Aviso de pago de Mercado Pago (webhook). No se cree en el aviso: se le pregunta a MP por el pago."""
        ip = request.client.host if request.client else "?"
        if avisos.bloqueado(ip):
            raise Fallo(429, "muchos_intentos", "Muchos avisos seguidos.")
        avisos.fallo(ip)
        q = request.query_params
        try:
            cuerpo = await request.json()
        except ValueError:
            cuerpo = {}
        cuerpo = cuerpo if isinstance(cuerpo, dict) else {}
        tipo = q.get("type") or q.get("topic") or cuerpo.get("type") or cuerpo.get("topic") or ""
        data = cuerpo.get("data") if isinstance(cuerpo.get("data"), dict) else {}
        pago_id = str(q.get("data.id") or data.get("id") or q.get("id") or "")[:20]
        if tipo != "payment" or not pago_id:
            return {"ok": True}
        secreto = con_base(lambda: credenciales.leer(CLAVE_FIRMA))
        if secreto and not firma_valida(secreto, request.headers.get("x-signature"),
                                        request.headers.get("x-request-id"), pago_id):
            raise Fallo(401, "firma", "Aviso no válido.")
        con_base(lambda: regalos.verificar_pago(pago_id))
        return {"ok": True}

    @app.get("/robots.txt")
    def robots():
        if sitio_prueba():
            return PlainTextResponse("User-agent: *\nDisallow: /\n")
        dominio = contacto_negocio().get("dominio", "").rstrip("/")
        texto ="User-agent: *\nAllow: /\nDisallow: /panel\nDisallow: /api/\n"
        if dominio:
            texto += "Sitemap: %s/sitemap.xml\n" % dominio
        return PlainTextResponse(texto)

    @app.get("/sitemap.xml")
    def sitemap():
        dominio = contacto_negocio().get("dominio", "").rstrip("/")
        if not dominio:
            raise Fallo(404, "no_existe", "Todavía no hay dominio.")
        xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               "<url><loc>%s/</loc><lastmod>%s</lastmod></url></urlset>"
               % (escape(dominio), ahora_argentina().date().isoformat()))
        return Response(xml, media_type="application/xml")

    # --- la página web (en "/") y el panel de Antonela (en "/panel") ---

    if WEB.exists():
        app.mount("/web", StaticFiles(directory=str(WEB)), name="web")

        @app.get("/")
        def web():
            html = (WEB / "index.html").read_text(encoding="utf-8")
            datos = con_base(lambda: datos_publicos(almacen))
            html = html.replace("<!--DATOS-ESTRUCTURADOS-->", cabecera_seo(datos))
            return HTMLResponse(html.replace("<!--PREGUNTAS-->", preguntas_html(datos["preguntas"])))

    if PANEL.exists():
        app.mount("/static", StaticFiles(directory=str(PANEL)), name="static")

        @app.get("/panel")
        def panel():
            return FileResponse(str(PANEL / "index.html"))

    return app


def contacto_negocio():
    try:
        return load_config(ROOT / "config" / "negocio.json").get("contacto", {})
    except (OSError, ValueError):
        return {}


DIAS_ES = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def horario_en_palabras(horario):
    """'lunes a viernes de 10:00 a 19:00 y sábado de 10:00 a 16:00'."""
    grupos = []
    for h in sorted(horario, key=lambda x: x["dia_semana"]):
        ultimo = grupos[-1] if grupos else None
        if (ultimo and ultimo["desde"] == h["desde"] and ultimo["hasta"] == h["hasta"]
                and ultimo["fin"] == h["dia_semana"] - 1):
            ultimo["fin"] = h["dia_semana"]
        else:
            grupos.append({"ini": h["dia_semana"], "fin": h["dia_semana"], "desde": h["desde"], "hasta": h["hasta"]})
    partes = [("%s a %s" % (DIAS_ES[g["ini"]], DIAS_ES[g["fin"]]) if g["fin"] > g["ini"] else DIAS_ES[g["ini"]])
              + " de %s a %s" % (g["desde"], g["hasta"]) for g in grupos]
    if len(partes) > 1:
        return ", ".join(partes[:-1]) + " y " + partes[-1]
    return partes[0] if partes else ""


def _plata(n):
    return "$" + "{:,}".format(n).replace(",", ".")


def preguntas_frecuentes(servicios, packs, horario, pautas, contacto):
    """Preguntas frecuentes armadas SOLO con datos de la base (sirven a las clientas y a Google)."""
    pf = []
    if contacto.get("direccion"):
        pf.append(("¿Dónde queda la estética en Trelew?",
                   "Estamos en %s, %s." % (contacto["direccion"], contacto.get("ciudad") or "Trelew, Chubut")))
    if horario:
        pf.append(("¿Qué días y horarios atienden?",
                   "Atendemos %s. Los días que cerramos aparecen en esta página." % horario_en_palabras(horario)))
    con_precio = [s for s in servicios if s["precio"] is not None]
    if con_precio:
        texto = ", ".join("%s %s" % (s["nombre"], _plata(s["precio"])) for s in con_precio) + "."
        if packs:
            ses = sorted({p["sesiones"] for p in packs})
            desc = sorted({p["descuento_pct"] for p in packs})
            texto += " Hay packs de %s sesiones%s." % (" u ".join(str(x) for x in ses),
                                                       " con %d%% de descuento" % desc[0] if len(desc) == 1 else " con descuento")
        pf.append(("¿Cuánto sale una sesión?", texto))
    if pautas.get("sena"):
        pf.append(("¿Hay que dejar seña para reservar?",
                   pautas["sena"] + (" " + pautas["cancelacion"] if pautas.get("cancelacion") else "")))
    pf.append(("¿Cuántas sesiones voy a necesitar?",
               "Depende de la zona y de tu objetivo. Cada zona se evalúa antes de tratarla, y el plan y la cantidad "
               "de sesiones se definen en la evaluación."))
    if contacto.get("whatsapp"):
        pf.append(("¿Cómo pido un turno?", "Escribinos por WhatsApp desde el botón \"Pedí tu turno\" de esta página."))
    elif contacto.get("instagram"):
        pf.append(("¿Cómo pido un turno?", "Escribinos por Instagram (@%s) desde el botón \"Pedí tu turno\" de esta página."
                   % contacto["instagram"]))
    return [{"pregunta": p, "respuesta": r} for p, r in pf]


def datos_publicos(almacen):
    """Lo que puede ver cualquiera en la web. Nunca clientas, turnos ni teléfonos personales."""
    servicios = almacen.servicios()
    nombres = {s["id"]: s["nombre"] for s in servicios}
    crudo = contacto_negocio()
    contacto = {k: crudo.get(k, "") for k in ("marca", "direccion", "ciudad", "instagram", "whatsapp", "dominio", "google_maps",
                                              "habilitacion", "email_datos")}
    servicios = [{"nombre": s["nombre"], "precio": s["precio"], "duracion_min": s["duracion_min"]} for s in servicios]
    packs = [{"servicio": nombres[p["servicio_id"]], "sesiones": p["sesiones"], "descuento_pct": p["descuento_pct"]}
             for p in almacen.packs() if p["servicio_id"] in nombres]
    horario, pautas = almacen.horario(), almacen.pautas()
    return {
        "servicios": servicios, "packs": packs, "horario": horario, "pautas": pautas, "contacto": contacto,
        "proximos_dias": proximos_dias(almacen, ahora_argentina().date(), 14),
        "novedades": [{"texto": n["texto"], "fecha": n["publicada"][:10]}
                      for n in almacen.novedades(limite=3, clase="novedad")],
        "promociones": [{"texto": n["texto"], "vence": n["vence"]}
                        for n in almacen.novedades(limite=4, clase="promo",
                                                   vigentes_desde=ahora_argentina().date().isoformat())],
        "hoy": ahora_argentina().date().isoformat(),
        "preguntas": preguntas_frecuentes(servicios, packs, horario, pautas, contacto),
    }


def _json_ld(objeto):
    texto = json.dumps(objeto, ensure_ascii=False).replace("<", "\\u003c")
    return '<script type="application/ld+json">%s</script>' % texto


def cabecera_seo(datos):
    """Enlace canónico (si hay dominio) + datos estructurados de Google: el negocio y sus preguntas frecuentes."""
    dias = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    c = datos["contacto"]
    base = c["dominio"].rstrip("/") if c.get("dominio") else ""
    ficha = {
        "@context": "https://schema.org", "@type": "BeautySalon",
        "name": c.get("marca") or "Antonela · Bienestar y belleza",
        "description": "Estética en Trelew: modelación facial y corporal, aparatología, masajes, criolipólisis, "
                       "ultracavitación, masaje reductor, maderoterapia, drenaje linfático manual y depilación láser.",
        "image": [base + "/web/logo-fondo-claro.jpg", base + "/web/fotos/gabinete-masajes.jpg",
                  base + "/web/fotos/gabinete-aparatologia.jpg"],
        "address": {"@type": "PostalAddress", "streetAddress": c.get("direccion", ""),
                    "addressLocality": "Trelew", "addressRegion": "Chubut", "addressCountry": "AR"},
        "areaServed": {"@type": "City", "name": "Trelew"},
        "openingHoursSpecification": [{"@type": "OpeningHoursSpecification", "dayOfWeek": dias[h["dia_semana"]],
                                       "opens": h["desde"], "closes": h["hasta"]} for h in datos["horario"]],
        "makesOffer": [{"@type": "Offer", "name": s["nombre"], "price": s["precio"], "priceCurrency": "ARS"}
                       for s in datos["servicios"] if s["precio"] is not None],
    }
    if base:
        ficha["url"] = base + "/"
    if c.get("google_maps"):
        ficha["hasMap"] = c["google_maps"]
    otros = [x for x in (("https://www.instagram.com/%s/" % c["instagram"]) if c.get("instagram") else None,
                         c.get("google_maps") or None) if x]
    if otros:
        ficha["sameAs"] = otros
    partes = [_json_ld(ficha)]
    if datos["preguntas"]:
        partes.append(_json_ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": p["pregunta"], "acceptedAnswer": {"@type": "Answer", "text": p["respuesta"]}}
            for p in datos["preguntas"]]}))
    if base:
        url = escape(base + "/", quote=True)
        partes.insert(0, '<link rel="canonical" href="%s"><meta property="og:url" content="%s">' % (url, url))
    return "\n".join(partes)


def preguntas_html(preguntas):
    """Las preguntas frecuentes escritas en la página (Google las lee aunque no corra JavaScript)."""
    return "\n".join('<details class="pregunta revelar"><summary>%s</summary><p>%s</p></details>'
                     % (escape(p["pregunta"]), escape(p["respuesta"])) for p in preguntas)
