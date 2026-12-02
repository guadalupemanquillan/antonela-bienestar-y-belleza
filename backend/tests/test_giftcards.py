"""Pruebas de la gift card con Mercado Pago SIMULADO (DEC-12).

No se conecta a Mercado Pago de verdad: un MP de mentira guarda las preferencias y los pagos.
Cubre: sin claves, pago aprobado, pago rechazado, aviso falso, aviso repetido, monto que no coincide,
firma del aviso, canje desde el panel y que el modo real necesite la base fija.
"""
import hashlib
import hmac
import os
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    from fastapi.testclient import TestClient
    from app.api import crear_app
    from app.auth import hashear
    from app.credentials import nueva_clave
    from app.giftcards import contacto_valido, GiftError, sumar_meses
    HAY_DEPENDENCIAS = True
except ImportError:
    HAY_DEPENDENCIAS = False

from datetime import date

from app.config import load_config
from app.storage import AlmacenLocal


class MPSimulado:
    """Hace de Mercado Pago. `pagos` = lo que MP diría de cada pago."""
    preferencias = []
    pagos = {}
    tokens_usados = []

    def __init__(self, token):
        self.token = token
        MPSimulado.tokens_usados.append(token)

    def crear_preferencia(self, cuerpo, clave):
        MPSimulado.preferencias.append(cuerpo)
        return {"id": "pref-%d" % len(MPSimulado.preferencias), "init_point": "https://mp.example/real",
                "sandbox_init_point": "https://mp.example/prueba"}

    def pago(self, pago_id):
        p = MPSimulado.pagos.get(pago_id)
        return p if p and p.get("_token") == self.token else None


@unittest.skipUnless(HAY_DEPENDENCIAS, "faltan las dependencias de la API (usar .venv)")
class TestGiftCards(unittest.TestCase):
    def setUp(self):
        MPSimulado.preferencias, MPSimulado.pagos, MPSimulado.tokens_usados = [], {}, []
        self.tmp = tempfile.TemporaryDirectory()
        self.almacen = AlmacenLocal(Path(self.tmp.name) / "test.db")
        self.almacen.insertar_servicio({"nombre": "Masajes", "precio": 60000, "duracion_min": 60}, "antonela")
        self.contrasena = secrets.token_urlsafe(16)
        self.almacen.guardar_usuario("prueba", hashear(self.contrasena))
        app = crear_app(load_config(), self.almacen, secreto=secrets.token_urlsafe(48),
                        clave_cifrado=nueva_clave(), fabrica_mp=MPSimulado)
        self.c = TestClient(app)
        r = self.c.post("/api/v1/auth/login", json={"usuario": "prueba", "contrasena": self.contrasena})
        self.h = {"Authorization": "Bearer " + r.json()["token"]}
        self.token_prueba = "TEST-" + secrets.token_hex(12)

    def tearDown(self):
        self.almacen.cerrar()
        self.tmp.cleanup()

    # --- ayudas ---

    def conectar(self, vigencia=3):
        self.c.put("/api/v1/credenciales/MP_ACCESS_TOKEN_PRUEBA", json={"valor": self.token_prueba}, headers=self.h)
        r = self.c.put("/api/v1/giftcards/ajustes", headers=self.h, json={
            "vigencia_meses": vigencia, "modo": "prueba",
            "opciones": [{"tipo": "monto", "monto": 30000}, {"tipo": "servicio", "nombre": "Masajes", "monto": 60000}]})
        self.assertEqual(r.status_code, 200, r.text)

    def comprar(self, opcion=1, contacto="ana@example.com"):
        return self.c.post("/api/v1/publico/regalo", json={
            "de": "Ana", "para": "Sofi", "mensaje": "¡Feliz cumple!", "opcion_id": opcion, "contacto": contacto,
            "monto": 1})  # el monto que manda el navegador se ignora

    def pago_mp(self, pago_id, gc_id, estado="approved", monto=30000, moneda="ARS"):
        MPSimulado.pagos[pago_id] = {"_token": self.token_prueba, "id": int(pago_id), "status": estado,
                                     "external_reference": "GC-%d" % gc_id, "transaction_amount": monto,
                                     "currency_id": moneda}

    def aviso(self, pago_id, **kw):
        return self.c.post("/api/v1/mp/aviso", json={"type": "payment", "data": {"id": pago_id}}, **kw)

    # --- pruebas ---

    def test_sin_claves_no_se_vende(self):
        self.assertEqual(self.c.get("/api/v1/publico/regalo").json()["venta"], False)
        r = self.comprar()
        self.assertEqual(r.status_code, 400)
        self.assertIn("escribiéndonos", r.json()["message"])
        self.assertEqual(MPSimulado.preferencias, [])
        falta = self.c.get("/api/v1/giftcards", headers=self.h).json()["estado"]["falta"]
        self.assertEqual(len(falta), 3)

    def test_pago_aprobado_muestra_la_gift_card(self):
        self.conectar()
        publico = self.c.get("/api/v1/publico/regalo").json()
        self.assertTrue(publico["venta"])
        self.assertEqual([o["monto"] for o in publico["opciones"]], [30000, 60000])
        r = self.comprar()
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["url_pago"], "https://mp.example/prueba")
        token = r.json()["token"]
        [pref] = MPSimulado.preferencias
        self.assertEqual(pref["items"][0]["unit_price"], 30000)  # sale de la lista, no del navegador
        self.assertNotIn("ana@example.com", str(pref))  # los datos de la clienta no van a MP
        [gc] = self.almacen.gift_cards()
        self.assertEqual(gc["estado"], "pendiente")
        # antes de pagar no se ve el código
        self.assertNotIn("codigo", self.c.get("/api/v1/publico/regalo/" + token).json())
        self.pago_mp("111", gc["id"])
        self.assertEqual(self.aviso("111").status_code, 200)
        v = self.c.get("/api/v1/publico/regalo/" + token).json()
        self.assertEqual(v["estado"], "pagada")
        self.assertRegex(v["codigo"], r"^BYB-[A-Z2-9]{4}-[A-Z2-9]{4}$")
        self.assertEqual(v["vence"], sumar_meses(date.today(), 3).isoformat())
        self.assertEqual((v["de"], v["para"], v["regalo"]), ("Ana", "Sofi", "Gift card de $30.000"))

    def test_al_volver_de_mp_se_verifica_sin_aviso(self):
        self.conectar()
        token = self.comprar(opcion=2).json()["token"]
        [gc] = self.almacen.gift_cards()
        self.pago_mp("222", gc["id"], monto=60000)
        v = self.c.get("/api/v1/publico/regalo/%s?pago=222" % token).json()
        self.assertEqual(v["estado"], "pagada")
        self.assertEqual(v["regalo"], "Masajes")

    def test_pago_rechazado_queda_pendiente(self):
        self.conectar()
        token = self.comprar().json()["token"]
        [gc] = self.almacen.gift_cards()
        self.pago_mp("333", gc["id"], estado="rejected")
        self.aviso("333")
        v = self.c.get("/api/v1/publico/regalo/" + token).json()
        self.assertEqual(v["estado"], "pendiente")
        self.assertEqual(v["ultimo_intento"], "rejected")
        self.assertNotIn("codigo", v)

    def test_aviso_falso_no_cambia_nada(self):
        self.conectar()
        self.comprar()
        [gc] = self.almacen.gift_cards()
        # 1) un pago que MP no conoce
        self.assertEqual(self.aviso("999").status_code, 200)
        # 2) basura en el aviso
        self.assertEqual(self.aviso("1; DROP TABLE gift_cards").status_code, 200)
        self.assertEqual(self.c.post("/api/v1/mp/aviso", content=b"no es json").status_code, 200)
        # 3) un pago aprobado de OTRA cuenta (otro token) que dice ser nuestro
        MPSimulado.pagos["444"] = {"_token": "TEST-otra-cuenta", "status": "approved",
                                   "external_reference": "GC-%d" % gc["id"], "transaction_amount": 30000,
                                   "currency_id": "ARS"}
        self.aviso("444")
        # 4) un pago aprobado pero por menos plata, o en otra moneda
        self.pago_mp("555", gc["id"], monto=10)
        self.aviso("555")
        self.pago_mp("556", gc["id"], moneda="USD")
        self.aviso("556")
        self.assertEqual(self.almacen.gift_card(gc["id"])["estado"], "pendiente")

    def test_aviso_repetido_no_duplica(self):
        self.conectar()
        self.comprar()
        [gc] = self.almacen.gift_cards()
        self.pago_mp("666", gc["id"])
        self.aviso("666")
        antes = self.almacen.gift_card(gc["id"])
        for _ in range(3):
            self.aviso("666")
        self.c.get("/api/v1/mp/aviso?topic=payment&id=666")
        despues = self.almacen.gift_card(gc["id"])
        self.assertEqual(antes, despues)
        pagos = [a for a in self.almacen.actividad(limite=50) if a["accion"] == "se pagó una gift card"]
        self.assertEqual(len(pagos), 1)
        # el mismo pago no sirve para pagar OTRA gift card
        self.comprar()
        otra = self.almacen.gift_cards()[0]
        self.aviso("666")
        self.assertEqual(self.almacen.gift_card(otra["id"])["estado"], "pendiente")

    def test_firma_del_aviso(self):
        self.conectar()
        secreto = secrets.token_hex(16)
        self.c.put("/api/v1/credenciales/MP_WEBHOOK_SECRET", json={"valor": secreto}, headers=self.h)
        self.comprar()
        [gc] = self.almacen.gift_cards()
        self.pago_mp("777", gc["id"])
        self.assertEqual(self.aviso("777").status_code, 401)  # sin firma
        self.assertEqual(self.aviso("777", headers={"x-signature": "ts=1,v1=mala", "x-request-id": "r"}).status_code, 401)
        firma = hmac.new(secreto.encode(), b"id:777;request-id:r1;ts:1700;", hashlib.sha256).hexdigest()
        r = self.aviso("777", headers={"x-signature": "ts=1700,v1=" + firma, "x-request-id": "r1"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.almacen.gift_card(gc["id"])["estado"], "pagada")

    def test_canjear_desde_el_panel(self):
        self.conectar()
        self.comprar()
        [gc] = self.almacen.gift_cards()
        r = self.c.post("/api/v1/giftcards/%d/canjear" % gc["id"], headers=self.h)
        self.assertEqual(r.status_code, 400)  # todavía no está pagada
        self.pago_mp("888", gc["id"])
        self.aviso("888")
        self.assertEqual(self.c.post("/api/v1/giftcards/%d/canjear" % gc["id"]).status_code, 401)  # sin login
        self.assertEqual(self.c.post("/api/v1/giftcards/%d/canjear" % gc["id"], headers=self.h).status_code, 200)
        lista = self.c.get("/api/v1/giftcards", headers=self.h).json()["tarjetas"]
        self.assertEqual(lista[0]["estado"], "canjeada")
        self.assertEqual(lista[0]["contacto"], "ana@example.com")
        self.assertEqual(self.c.post("/api/v1/giftcards/%d/canjear" % gc["id"], headers=self.h).status_code, 400)

    def test_vencida(self):
        self.conectar()
        self.comprar()
        [gc] = self.almacen.gift_cards()
        self.pago_mp("901", gc["id"])
        self.aviso("901")
        self.almacen.db.execute("UPDATE gift_cards SET vence = '2020-01-01' WHERE id = ?", (gc["id"],))
        self.assertEqual(self.almacen.gift_cards()[0]["estado"], "vencida")
        self.assertEqual(self.c.post("/api/v1/giftcards/%d/canjear" % gc["id"], headers=self.h).status_code, 400)

    def test_validaciones_del_formulario(self):
        self.conectar()
        self.assertEqual(self.comprar(contacto="no sirve").status_code, 400)
        self.assertEqual(self.comprar(opcion=9).status_code, 400)
        r = self.c.post("/api/v1/publico/regalo", json={"de": "   ", "para": "Sofi", "opcion_id": 1, "contacto": "2804123456"})
        self.assertEqual(r.status_code, 400)
        r = self.c.post("/api/v1/publico/regalo", json={"de": "A" * 300, "para": "B", "opcion_id": 1, "contacto": "2804123456"})
        self.assertEqual(r.status_code, 422)
        self.assertEqual(contacto_valido("+54 9 280 412-3456"), "+54 9 280 412-3456")
        with self.assertRaises(GiftError):
            contacto_valido("hola@")

    def test_limite_de_compras_seguidas(self):
        self.conectar()
        codigos = [self.comprar().status_code for _ in range(6)]
        self.assertEqual(codigos[-1], 429)

    def test_ajustes_y_modo_real(self):
        r = self.c.put("/api/v1/giftcards/ajustes", headers=self.h,
                       json={"opciones": [{"tipo": "servicio", "nombre": "Inventado", "monto": 5000}], "vigencia_meses": 3})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.c.put("/api/v1/giftcards/ajustes", json={"vigencia_meses": 3}).status_code, 401)
        with mock.patch.dict(os.environ, {"BASE_FIJA": ""}):
            r = self.c.put("/api/v1/giftcards/ajustes", headers=self.h, json={"vigencia_meses": 3, "modo": "real"})
            self.assertEqual(r.status_code, 400)
            self.assertIn("base fija", r.json()["message"])
        with mock.patch.dict(os.environ, {"BASE_FIJA": "1"}):
            self.c.put("/api/v1/credenciales/MP_ACCESS_TOKEN", json={"valor": "APP_USR-real"}, headers=self.h)
            r = self.c.put("/api/v1/giftcards/ajustes", headers=self.h, json={
                "vigencia_meses": 6, "modo": "real", "opciones": [{"tipo": "monto", "monto": 20000}]})
            self.assertEqual(r.status_code, 200)
            r = self.comprar()
            self.assertEqual(r.json()["url_pago"], "https://mp.example/real")
            self.assertEqual(MPSimulado.tokens_usados[-1], "APP_USR-real")

    def test_claves_nunca_se_devuelven(self):
        self.conectar()
        todo = self.c.get("/api/v1/giftcards", headers=self.h).text + self.c.get("/api/v1/credenciales", headers=self.h).text \
            + self.c.get("/api/v1/publico/regalo").text
        self.assertNotIn(self.token_prueba, todo)
        self.assertNotIn("ana@", self.c.get("/api/v1/publico/regalo").text)


if __name__ == "__main__":
    unittest.main()
