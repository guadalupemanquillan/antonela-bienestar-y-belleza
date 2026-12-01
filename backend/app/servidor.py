"""Arranque del panel (desde backend/, con el entorno .venv):

  python -m app.servidor preparar   -> crea el .env con claves al azar (si no existe) y carga el negocio
  python -m app.servidor usuario    -> crea o cambia el usuario y la contraseña de Antonela (la escribe ella)
  python -m app.servidor            -> levanta el panel en http://127.0.0.1:APP_PORT

El .env nunca se sube a GitHub. Las claves de nivel 1 (JWT_SECRET, ENCRYPTION_KEY) viven ahí.
"""
import getpass
import os
import secrets
import sys

from .config import ROOT, load_config
from .negocio import cargar_negocio
from .storage import crear_almacen

ENV = ROOT / ".env"


def leer_env(ruta=ENV):
    """Carga el .env en las variables de entorno (sin pisar las que ya existen)."""
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#") and "=" in linea:
            k, v = linea.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def preparar():
    from .credentials import nueva_clave
    if ENV.exists():
        print("El .env ya existe: no lo toqué.")
    else:
        ENV.write_text(
            "# Claves de nivel 1. NUNCA subir este archivo a GitHub.\n"
            "JWT_SECRET=%s\nJWT_EXPIRATION=43200\nENCRYPTION_KEY=%s\n"
            "APP_ENV=development\nAPP_PORT=8000\n" % (secrets.token_urlsafe(48), nueva_clave()),
            encoding="utf-8")
        print("Creé el .env con claves nuevas al azar.")
    almacen = crear_almacen(load_config())
    try:
        hecho = cargar_negocio(almacen)
        print("Datos del negocio: %s." % ("ya estaban" if not any(hecho.values()) else hecho))
    finally:
        almacen.cerrar()


def crear_usuario():
    from .auth import AuthError, hashear
    usuario = input("Usuario (por ejemplo: antonela): ").strip()
    if not usuario:
        print("Falta el usuario.")
        return 1
    contrasena = getpass.getpass("Contraseña (no se ve al escribir, mínimo 10 letras o números): ")
    if contrasena != getpass.getpass("Repetila: "):
        print("No coinciden. Probá de nuevo.")
        return 1
    try:
        h = hashear(contrasena)
    except AuthError as e:
        print(str(e))
        return 1
    almacen = crear_almacen(load_config())
    try:
        almacen.guardar_usuario(usuario, h)
    finally:
        almacen.cerrar()
    print("Listo. Ya podés entrar al panel con ese usuario.")
    return 0


def usuario_desde_variables(almacen):
    """Para servidores sin consola (Render gratis): si el servidor tiene PANEL_USUARIO y PANEL_CONTRASENA
    y ese usuario todavía no existe, lo crea. Si ya existe, no lo toca. La contraseña nunca se muestra."""
    from .auth import AuthError, hashear
    usuario = os.environ.get("PANEL_USUARIO", "").strip()
    contrasena = os.environ.get("PANEL_CONTRASENA", "")
    if not usuario or not contrasena or almacen.usuario(usuario):
        return False
    try:
        h = hashear(contrasena)
    except AuthError as e:
        # Una contraseña corta no puede tirar abajo la web: no se crea el usuario y se avisa en el registro.
        print("No creé el usuario del panel: %s Cambiá PANEL_CONTRASENA en el servidor." % e)
        return False
    almacen.guardar_usuario(usuario, h)
    print("Creé el usuario del panel desde las variables del servidor.")
    return True


def servir():
    import uvicorn
    from .api import crear_app
    from .auth import AuthError
    from .credentials import CredencialError
    try:
        almacen = crear_almacen(load_config())
        cargar_negocio(almacen)   # la primera vez carga precios, horario y pautas; después no pisa nada
        usuario_desde_variables(almacen)
        app = crear_app(load_config(), almacen)
    except (AuthError, CredencialError) as e:
        print(str(e), "Corré primero: python -m app.servidor preparar (o cargá las variables en el servidor)")
        return 1
    # Render avisa el puerto en PORT; EasyPanel y la compu usan APP_PORT.
    puerto = int(os.environ.get("PORT") or os.environ.get("APP_PORT", "8000"))
    host = os.environ.get("APP_HOST", "127.0.0.1")
    print("Web en http://%s:%d  ·  Panel en http://%s:%d/panel" % (host, puerto, host, puerto))
    # Detrás del proxy del servidor (EasyPanel), la IP real de cada visita viene en las cabeceras.
    uvicorn.run(app, host=host, port=puerto, log_level="warning", proxy_headers=True,
                forwarded_allow_ips=os.environ.get("FORWARDED_ALLOW_IPS", "127.0.0.1"))
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    if argv[:1] == ["preparar"]:
        preparar()
        return 0
    leer_env()
    if argv[:1] == ["usuario"]:
        return crear_usuario()
    return servir()


if __name__ == "__main__":
    sys.exit(main())
