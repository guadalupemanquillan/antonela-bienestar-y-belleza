# Publicar la web y el panel de Antonela

Camino del curso (Día 18): **VPS de Hostinger + EasyPanel**. Queda todo en un solo lugar: la web pública (`/`), el panel de Antonela (`/panel`), los agentes y la base.

## Lo que hace falta (lo consigue Guada)

- [ ] **VPS de Hostinger** con EasyPanel (el plan más barato alcanza; elegir 12 meses).
- [ ] **Repositorio privado en GitHub** con esta carpeta (el `.gitignore` ya deja afuera `.env`, `data/` y `.venv`).
- [ ] **Dominio** (por ejemplo `bienestarybelleza.com.ar`, se compra en NIC Argentina o en Hostinger). Mientras no esté, EasyPanel da una dirección gratis para probar.

## Paso a paso en EasyPanel

1. **Crear proyecto** → nombre `antonela`.
2. **+ Servicio → App** → nombre `web`.
3. **Fuente:** GitHub → el repositorio privado → rama `main`. **Construcción:** `Dockerfile` (está en la raíz).
4. **Variables de entorno** (Environment). Son claves de nivel 1: se generan una sola vez y no se comparten.
   ```
   JWT_SECRET=<48 caracteres al azar>
   ENCRYPTION_KEY=<clave Fernet>
   JWT_EXPIRATION=43200
   FORWARDED_ALLOW_IPS=*
   ```
   Para generarlas, en la compu (carpeta `backend`):
   ```
   .venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(48))"
   .venv\Scripts\python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```
   **Guardar ENCRYPTION_KEY en un lugar seguro:** si se pierde, no se pueden leer las claves guardadas en el panel.
5. **Volumen (Mounts):** tipo Volume, nombre `datos`, ruta `/app/data`. Ahí vive la base de Antonela y no se pierde al actualizar.
6. **Dominio (Domains):** puerto `8000`. Primero la dirección gratis de EasyPanel; cuando esté el dominio, agregarlo y activar HTTPS (EasyPanel lo hace solo).
7. **Deploy.** Al arrancar, el sistema carga solo los precios, el horario y las pautas (`config/negocio.json`).
8. **Crear el usuario de Antonela:** en EasyPanel → la app → **Console**, escribir:
   ```
   python -m app.servidor usuario
   ```
   Antonela (o Guada con ella) elige el usuario y escribe su contraseña (mínimo 10 caracteres). No se manda por WhatsApp ni se anota en el proyecto.
9. Probar: la web en la dirección, y el panel en `/panel`. Escribirle al Orquestador "pasame el reporte".

## Después de publicar

- **Dominio listo** → cargarlo en `config/negocio.json` → `contacto.dominio` (con `https://`), subir el cambio y volver a hacer Deploy. Así se activan `sitemap.xml` y el enlace canónico para Google.
- **Google:** dar de alta la web en Google Search Console y crear el Perfil de Empresa en Google Maps (guía: `skills/jefe_web/seo-local-trelew.md`). Cuando exista, cargar el enlace en `contacto.google_maps`.
- **WhatsApp nuevo** → `contacto.whatsapp` (solo números, con 549 adelante). El botón "Pedí tu turno" y "La quiero" de las promos pasan solos a WhatsApp.
- **Tareas automáticas:** siguen apagadas. Se prenden de a una en `config/crons.json` después de probarlas (Día 21), y se agrega en EasyPanel un segundo servicio con el mismo repositorio y el comando `python -m app.cli crons-servir`, con el mismo volumen.

## Probar con Docker en la compu (opcional)

```
docker compose up --build
```
Usa el `.env` de la carpeta y abre la web en http://127.0.0.1:8000.

## Volver atrás

EasyPanel guarda cada Deploy: en la app → **Deployments** → elegir el anterior → **Redeploy**. La base no se toca (está en el volumen).

## Seguridad (lo que ya trae)

- Corre sin permisos de administrador dentro del contenedor.
- La imagen no lleva `.env`, la base, los documentos del proyecto ni las pruebas.
- El panel no lo indexa Google (`noindex` y `robots.txt`), pide login y frena los intentos repetidos.
- Lo público nunca muestra clientas, turnos ni teléfonos personales.

## Link de prueba en Render (gratis, mientras no está el VPS)

Sirve para que Antonela mire la web y el panel. **No es lo definitivo:** en el plan gratis la base se borra cuando el servicio se reinicia y la primera visita tarda casi un minuto en despertar. Google no guarda este link (`SITIO_PRUEBA=1`).

1. render.com → entrar con GitHub → autorizar solo el repositorio `antonela-bienestar-y-belleza`.
2. **New → Blueprint** → elegir el repositorio. Render lee `render.yaml` (Docker, plan Free, claves al azar).
3. Completar a mano `PANEL_USUARIO` y `PANEL_CONTRASENA` (mínimo 10 caracteres). No se anotan en el proyecto ni se mandan por WhatsApp.
4. **Apply** y esperar el primer Deploy (unos minutos). El link queda como `https://antonela-bienestar-y-belleza.onrender.com` (web) y `/panel`.
