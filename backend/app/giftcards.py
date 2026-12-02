"""Gift cards con Mercado Pago Checkout Pro (DEC-12).

Cómo funciona:
- La clienta completa el formulario en la web. El monto SIEMPRE sale de la lista que cargó Antonela
  (nunca de lo que manda el navegador).
- Se crea una "preferencia" en Mercado Pago y la clienta paga EN LA PÁGINA DE MERCADO PAGO:
  este sistema nunca ve datos de tarjeta.
- Cuando llega un aviso de pago (webhook) o la clienta vuelve a la web, se le PREGUNTA A MERCADO PAGO
  por ese pago. Solo si MP dice "aprobado", con el mismo monto, en pesos y con nuestra referencia,
  la gift card pasa a "pagada". Un aviso falso o repetido no cambia nada.
- La plata va directo a la cuenta de Antonela. Este módulo nunca devuelve ni mueve plata (DEC-12).
- Las claves de MP son de nivel 3 (cifradas, se cargan en el panel). Nunca en el código.
"""
import hashlib
import hmac
import os
import re
import secrets
from datetime import date, timedelta

import httpx

API_MP = "https://api.mercadopago.com"
CLAVE_PRUEBA = "MP_ACCESS_TOKEN_PRUEBA"
CLAVE_REAL = "MP_ACCESS_TOKEN"
CLAVE_FIRMA = "MP_WEBHOOK_SECRET"
MODOS = ("prueba", "real")
ALFABETO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sin 0/O ni 1/I, para dictarlo sin errores
EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{2,}$")
MAX_OPCIONES = 12


class GiftError(Exception):
    """Algo que la clienta o Antonela tienen que corregir (mensaje simple)."""


class MercadoPagoError(Exception):
    """Mercado Pago no respondió o respondió mal (no se muestra el detalle)."""


def base_fija():
    """True cuando la base es permanente (VPS o Supabase). En Render gratis se borra con cada
    reinicio: ahí NO se puede pasar a cobrar de verdad (se configura con BASE_FIJA=1 en el servidor)."""
    return os.environ.get("BASE_FIJA", "") == "1"


def nuevo_codigo():
    return "BYB-" + "".join(secrets.choice(ALFABETO) for _ in range(4)) + "-" + "".join(
        secrets.choice(ALFABETO) for _ in range(4))


def contacto_valido(texto):
    """Mail o WhatsApp de quien compra. Devuelve el texto limpio o lanza GiftError."""
    t = (texto or "").strip()
    if EMAIL.match(t) and len(t) <= 120:
        return t.lower()
    digitos = re.sub(r"\D", "", t)
    if re.fullmatch(r"[\d\s()+\-]{8,25}", t) and 8 <= len(digitos) <= 15:
        return t
    raise GiftError("Poné un mail o un WhatsApp válido para mandarte la gift card.")


def limpiar_ajustes(datos, servicios):
    """Valida lo que carga Antonela: opciones (monto o servicio) y vigencia en meses."""
    opciones = []
    nombres_servicios = {s["nombre"] for s in servicios}
    for o in (datos.get("opciones") or [])[:MAX_OPCIONES]:
        tipo = o.get("tipo")
        try:
            monto = int(o.get("monto"))
        except (TypeError, ValueError):
            raise GiftError("Cada opción necesita un monto en pesos.")
        if not 1000 <= monto <= 5000000:
            raise GiftError("El monto tiene que estar entre $1.000 y $5.000.000.")
        if tipo == "servicio":
            nombre = (o.get("nombre") or "").strip()
            if nombre not in nombres_servicios:
                raise GiftError("Ese servicio no está en tu lista de servicios.")
        elif tipo == "monto":
            nombre = "Gift card de $" + "{:,}".format(monto).replace(",", ".")
        else:
            raise GiftError("Cada opción es un monto o un servicio.")
        opciones.append({"id": len(opciones) + 1, "tipo": tipo, "nombre": nombre, "monto": monto})
    vigencia = datos.get("vigencia_meses")
    if vigencia in (None, ""):
        vigencia = None
    else:
        try:
            vigencia = int(vigencia)
        except (TypeError, ValueError):
            raise GiftError("La vigencia va en meses (de 1 a 24).")
        if not 1 <= vigencia <= 24:
            raise GiftError("La vigencia va en meses (de 1 a 24).")
    modo = datos.get("modo", "prueba")
    if modo not in MODOS:
        raise GiftError("El modo es prueba o real.")
    if modo == "real" and not base_fija():
        raise GiftError("Para cobrar de verdad primero hace falta la base fija (VPS o Supabase). "
                        "En el link de prueba se borra todo con cada reinicio.")
    return {"opciones": opciones, "vigencia_meses": vigencia, "modo": modo}


def sumar_meses(dia, meses):
    m = dia.month - 1 + meses
    anio, mes = dia.year + m // 12, m % 12 + 1
    for d in (dia.day, 30, 29, 28):
        try:
            return date(anio, mes, d)
        except ValueError:
            continue


def firma_valida(secreto, encabezado, request_id, data_id):
    """Firma del aviso de MP (x-signature: "ts=...,v1=..."). Solo se mira si Antonela cargó el secreto.
    Igual, SIEMPRE se le pregunta a MP por el pago antes de marcar nada."""
    partes = dict(p.strip().split("=", 1) for p in (encabezado or "").split(",") if "=" in p)
    if not partes.get("ts") or not partes.get("v1"):
        return False
    manifiesto = "id:%s;request-id:%s;ts:%s;" % (str(data_id).lower(), request_id or "", partes["ts"])
    esperada = hmac.new(secreto.encode("utf-8"), manifiesto.encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperada, partes["v1"])


class MercadoPago:
    """Cliente mínimo de la API de MP. En las pruebas se reemplaza por uno simulado."""

    def __init__(self, token, tiempo=15):
        self.token, self.tiempo = token, tiempo

    def _pedir(self, metodo, ruta, **kw):
        try:
            r = httpx.request(metodo, API_MP + ruta, timeout=self.tiempo,
                              headers={"Authorization": "Bearer " + self.token}, **kw)
        except httpx.HTTPError:
            raise MercadoPagoError("sin respuesta")
        if r.status_code == 404:
            return None
        if r.status_code >= 300:
            raise MercadoPagoError("respuesta %d" % r.status_code)
        return r.json()

    def crear_preferencia(self, cuerpo, clave_idempotencia):
        try:
            r = httpx.post(API_MP + "/checkout/preferences", json=cuerpo, timeout=self.tiempo,
                           headers={"Authorization": "Bearer " + self.token,
                                    "X-Idempotency-Key": clave_idempotencia})
        except httpx.HTTPError:
            raise MercadoPagoError("sin respuesta")
        if r.status_code >= 300:
            raise MercadoPagoError("respuesta %d" % r.status_code)
        return r.json()

    def pago(self, pago_id):
        return self._pedir("GET", "/v1/payments/%s" % pago_id)


class Regalos:
    """Lógica de las gift cards. `fabrica_mp(token)` devuelve el cliente de MP (se cambia en las pruebas)."""

    def __init__(self, almacen, credenciales, fabrica_mp=MercadoPago):
        self.almacen, self.credenciales, self.fabrica_mp = almacen, credenciales, fabrica_mp

    # --- ajustes (los carga Antonela en el panel) ---

    def ajustes(self):
        a = self.almacen.ajuste("giftcards") or {}
        return {"opciones": a.get("opciones", []), "vigencia_meses": a.get("vigencia_meses"),
                "modo": a.get("modo", "prueba")}

    def guardar_ajustes(self, datos, actor):
        limpio = limpiar_ajustes(datos, self.almacen.servicios())
        self.almacen.guardar_ajuste("giftcards", limpio, actor)
        self.almacen.registrar_actividad(actor, "cambió los valores de la gift card",
                                         "modo %s" % limpio["modo"])
        return limpio

    def _token(self, modo=None):
        modo = modo or self.ajustes()["modo"]
        return self.credenciales.leer(CLAVE_PRUEBA if modo == "prueba" else CLAVE_REAL)

    def estado(self):
        """Para el panel: si está lista para vender y qué falta (sin mostrar ninguna clave)."""
        a = self.ajustes()
        falta = []
        if not self._token(a["modo"]):
            falta.append("la clave de Mercado Pago (%s)" % ("de prueba" if a["modo"] == "prueba" else "real"))
        if not a["opciones"]:
            falta.append("al menos un valor (monto o servicio)")
        if not a["vigencia_meses"]:
            falta.append("la vigencia")
        return dict(a, lista=not falta, falta=falta, base_fija=base_fija())

    def publico(self):
        """Para la web: si se puede comprar online y qué opciones hay. Nada más."""
        e = self.estado()
        if not e["lista"]:
            return {"venta": False, "opciones": [], "vigencia_meses": None}
        return {"venta": True, "modo": e["modo"], "vigencia_meses": e["vigencia_meses"],
                "opciones": [{"id": o["id"], "nombre": o["nombre"], "monto": o["monto"]} for o in e["opciones"]]}

    # --- compra ---

    def crear(self, datos, url_base):
        e = self.estado()
        if not e["lista"]:
            raise GiftError("Por ahora la gift card se compra escribiéndonos.")
        opcion = next((o for o in e["opciones"] if o["id"] == datos["opcion_id"]), None)
        if not opcion:
            raise GiftError("Elegí qué querés regalar.")
        contacto = contacto_valido(datos["contacto"])
        token_vista = secrets.token_urlsafe(24)
        for _ in range(5):
            codigo = nuevo_codigo()
            if not self.almacen.gift_card_por_codigo(codigo):
                break
        id_ = self.almacen.insertar_gift_card({
            "codigo": codigo, "token": token_vista, "de_nombre": datos["de"], "para_nombre": datos["para"],
            "mensaje": datos.get("mensaje") or "", "opcion": opcion["nombre"], "monto": opcion["monto"],
            "contacto": contacto, "modo": e["modo"], "vigencia_meses": e["vigencia_meses"]})
        url_volver = url_base.rstrip("/") + "/?regalo=" + token_vista + "#regalo"
        cuerpo = {
            "items": [{"id": "gift-card", "title": "Gift card Bienestar y Belleza · " + opcion["nombre"],
                       "quantity": 1, "unit_price": opcion["monto"], "currency_id": "ARS"}],
            "external_reference": "GC-%d" % id_,
            "back_urls": {"success": url_volver, "failure": url_volver, "pending": url_volver},
            "statement_descriptor": "BIENESTAR Y BELLEZA",
        }
        if url_base.startswith("https://"):
            cuerpo["auto_return"] = "approved"
            cuerpo["notification_url"] = url_base.rstrip("/") + "/api/v1/mp/aviso"
        pref = self.fabrica_mp(self._token(e["modo"])).crear_preferencia(cuerpo, "gc-%d-%s" % (id_, token_vista[:8]))
        url_pago = (pref.get("sandbox_init_point") if e["modo"] == "prueba" else None) or pref.get("init_point")
        if not url_pago:
            raise MercadoPagoError("sin link de pago")
        self.almacen.guardar_preferencia_gift_card(id_, str(pref.get("id", "")))
        return {"url_pago": url_pago, "token": token_vista}

    # --- confirmación del pago (siempre preguntándole a MP) ---

    def verificar_pago(self, pago_id):
        """Le pregunta a MP por el pago. Si está aprobado y coincide con una gift card nuestra, la marca pagada.
        Devuelve la gift card (o None si el aviso no corresponde a nada nuestro)."""
        pago_id = str(pago_id or "").strip()
        if not re.fullmatch(r"\d{1,20}", pago_id):
            return None
        ya = self.almacen.gift_card_por_pago(pago_id)
        if ya:
            return ya  # aviso repetido: no se toca nada
        for modo in MODOS:  # el pago puede ser de prueba o real; se pregunta con la clave que corresponda
            token = self._token(modo)
            if not token:
                continue
            pago = self.fabrica_mp(token).pago(pago_id)
            if pago:
                return self._aplicar(pago, pago_id, modo)
        return None

    def _aplicar(self, pago, pago_id, modo):
        ref = str(pago.get("external_reference") or "")
        m = re.fullmatch(r"GC-(\d{1,12})", ref)
        if not m:
            return None
        gc = self.almacen.gift_card(int(m.group(1)))
        if not gc or gc["modo"] != modo:
            return None
        estado = pago.get("status")
        if estado != "approved":
            if gc["estado"] == "pendiente":
                self.almacen.anotar_pago_no_aprobado(gc["id"], str(estado or "desconocido")[:30])
            return self.almacen.gift_card(gc["id"])
        try:
            monto_ok = float(pago.get("transaction_amount")) >= gc["monto"]
        except (TypeError, ValueError):
            monto_ok = False
        if not monto_ok or pago.get("currency_id") != "ARS":
            self.almacen.registrar_actividad("mercadopago", "pago que no coincide con la gift card", "gift card #%d" % gc["id"])
            return self.almacen.gift_card(gc["id"])
        if gc["estado"] != "pendiente":
            return gc
        vence = sumar_meses(date.today(), gc["vigencia_meses"]).isoformat()
        if self.almacen.marcar_gift_card_pagada(gc["id"], pago_id, vence):
            self.almacen.registrar_actividad("mercadopago", "se pagó una gift card", "gift card #%d" % gc["id"])
        return self.almacen.gift_card(gc["id"])

    def ver(self, token, pago_id=None):
        """Lo que ve la clienta al volver de MP. El código solo se muestra si está pagada."""
        if not token or not re.fullmatch(r"[A-Za-z0-9_\-]{20,64}", token):
            return None
        gc = self.almacen.gift_card_por_token(token)
        if not gc:
            return None
        if gc["estado"] == "pendiente" and pago_id:
            try:
                self.verificar_pago(pago_id)
            except MercadoPagoError:
                pass
            gc = self.almacen.gift_card_por_token(token)
        r = {"estado": gc["estado"], "de": gc["de_nombre"], "para": gc["para_nombre"], "mensaje": gc["mensaje"],
             "regalo": gc["opcion"], "modo": gc["modo"]}
        if gc["estado"] in ("pagada", "canjeada", "vencida"):
            r.update(codigo=gc["codigo"], vence=gc["vence"])
        else:
            r["ultimo_intento"] = gc["mp_estado"]
        return r
