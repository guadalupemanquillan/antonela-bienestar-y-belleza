# Project Memory

## Current State
- **Proyecto:** sistema de agentes de Bienestar y belleza (Antonela, estética en Trelew, Chubut). Coach: Guada.
- **Fuentes:** `START_PROJECT_PROMPT.md`, `Contexto/folleto-del-local.md` (folleto, equipos, gift card, Instagram; sin precios), `Contexto/marca/` (logos), `design/style_guide.md`. Guías del curso de Yami: `CURSO/MODULO 13, 14, 15, 16, 18, 21`.
- **Alcance (DEC-10, aprobado por Guada el 30/11/2026):** todos los agentes, crons ("opera solo"), Telegram, panel y web con su marca. Lo que sale hacia clientas siempre pasa por aprobación (regla del curso).
- **Hecho (30/11/2026):** IT-1 adaptador, IT-2 base, IT-8 aprobaciones, IT-13 datos del negocio (`config/negocio.json`), IT-11 crons (`config/crons.json`, todas apagadas), IT-5 API + login, IT-6 claves cifradas, IT-7 panel mobile con su marca (`frontend/panel/`), UJ-1 (chat y reporte en el panel), UJ-8 web pública con movimiento (`frontend/web/`, en `/`; panel en `/panel`), UJ-9 Jefe de web + SEO local, UJ-13 cerrar/abrir horarios por chat (la web se actualiza sola), agente de Actualización de la web (novedades con aprobación). 90 pruebas en verde con `backend/.venv`.
- **Cómo se levanta** (desde `backend/`, con `.venv\Scripts\python`): `-m app.servidor preparar` → `-m app.servidor usuario` (Antonela o Guada escriben la contraseña) → `-m app.servidor` (web en http://127.0.0.1:8000, panel en http://127.0.0.1:8000/panel).
- **Ojo:** la base local actual (`data/local.db`) tiene un usuario de PRUEBA ("prueba"). Borrar `data/` cuando Guada termine de mirar y crear el usuario real con `usuario`. El `.env` ya existe con claves al azar (no se sube a GitHub).
- **Hecho 01/12:** UJ-14 promociones por chat (sección Promociones en la web, con OK, se van solas al vencer). 97 pruebas en verde.
- **Publicado 01/12 (link de prueba, Render gratis):** https://antonela-bienestar-y-belleza-aqwe.onrender.com (web) y `/panel`. Servicio `antonela-bienestar-y-belleza-aqwe` (Blueprint "AntonelaG"). Revisado en celular y escritorio, sin errores. Usuario del panel = lo que Guada puso en PANEL_USUARIO (no el nombre del Blueprint). En el plan gratis la base se borra en cada reinicio/deploy y el usuario se vuelve a crear desde las variables. Queda un servicio viejo que falló (`antonela-bienestar-y-belleza`, Blueprint "antonela"): borrarlo. Arreglo de contraseña corta subido (307fc3a), 101 pruebas. Login del panel confirmado por Guada.
- **Hecho 01/12:** UJ-7 equipo de contenido para Instagram (Día 13): Radar, Guionista, Editora, Diseñadora en `backend/app/agents/contenido.py` + `skills/contenido/` (banco de 12 piezas del folleto). En el Chat, "Contenido de hoy" → "Para Instagram" en Aprobar (aprobar copia el texto y NO publica) → "Listas para publicar". Cron `contenido_diario` lunes a sábado 8:00, APAGADO. 121 pruebas en verde. Sin llave de IA usa el banco tal cual. Falta: 3 pruebas reales con Antonela, sus casos/textos, referentes y fotos.
- **Hecho 01/12:** UJ-15 "Mi estética" (pestaña Estética: agentes por sala, estado en vivo, ficha con lo de hoy; `config/estetica.json`, `backend/app/estetica.py`, `GET /api/v1/estetica`). 127 pruebas. **Sigue (DEC-11, aprobado):** UJ-16 biblioteca → UJ-17 imágenes con su marca, 3 por día → UJ-18 videos (necesita VPS) → UJ-19 publicar solo lo aprobado (necesita Meta). UJ-7 y UJ-15 están en la compu SIN subir a GitHub (Guada todavía no dijo que sí; subir publica Render).
- **Hecho 01/12:** fotos reales en la web ("Conocé el local", gift card recortada SIN el número personal) y video del local de fondo en la portada (sin sonido ni personas). Cada pieza de Instagram sugiere su foto. 134 pruebas. Maderoterapia confirmada (Guada, 01/12): en la web y en el banco de contenido; falta su precio y duración (no está en la lista de precios).
- **Hecho 01/12:** "Equipo en vivo" arriba de Mi estética (feed, traspasos, aprobar con el pulgar, simulador). Tratamientos de 1 hora confirmados. 137 pruebas. SIN subir a GitHub todavía.
- **Hecho 01/12:** 2 fotos más en "Conocé el local" (sala de espera, recepción; número de la puerta y QR tapados). Videos nuevos solo para contenido (sonido o persona). Depilación láser confirmada: en la web (tarjeta + foto) y en el banco de contenido; falta precio y zonas. Último commit subido: a604b0e; lo de la depilación láser todavía SIN subir.
- **Hecho 01/12:** pie legal (privacidad, turnos con pautas reales, arrepentimiento) + nota + accesos rápidos en la web. Faltan de Antonela: habilitación y mail para datos (`negocio.json` → contacto). Depilación láser + pie legal SIN subir.
- **Lo que seguía (pedido de Guada: publicar cuanto antes):** IT-10. Ya están `Dockerfile`, `docker-compose.yml` y `deployment/docs/deployment_guide.md`. Faltan de Guada: VPS de Hostinger con EasyPanel, repositorio privado en GitHub (la carpeta todavía NO es repositorio git) y dominio. Antes de publicar: borrar `data/` local (tiene usuario "prueba" y una promo de prueba) y crear el usuario real en el servidor.
- **Próximo (antes):** IT-12 Telegram (necesita el bot de Guada) y después M1 de a un agente: Datos (UJ-2, importar contactos), Recepcionista (UJ-3), Agenda (UJ-4), Recordatorios (UJ-5). M3 contenido ya está (UJ-7). Después M4 web, M5 fidelización, M6 VPS + prender crons. `/review` al cerrar M0.

## Blockers
- De Antonela, solo 2 cosas (`planning/questions.md`): chip nuevo para WhatsApp y datos de la seña (monto + alias).
- De Guada: llave de IA (sigue en `mock`), Supabase, VPS, bot de Telegram, dominio; confirmar si el número de la gift card es el personal.

## Reglas que más importan
- Nada sale hacia una clienta sin el OK de Antonela.
- Solo Antonela confirma, mueve o cancela turnos, marca señas, carga precios y claves.
- No se borra nada. No se toca plata. No se inventan precios ni pautas. No se prometen resultados.
- Todo mobile-first. El número personal de Antonela no va al proyecto.

## Key Files
- `backend/app/`: `llm.py`, `config.py`, `storage.py`, `approvals.py`, `skills.py`, `orchestrator.py`, `negocio.py`, `crons.py`, `auth.py`, `credentials.py`, `api.py`, `servidor.py`, `cli.py`.
- `backend/tests/` (3 archivos), `backend/supabase/schema.sql`, `config/agents.json`, `config/negocio.json`, `config/crons.json`, `skills/orquestador/*.md`, `frontend/panel/`, `frontend/vista-previa/index.html`.

## Key Context for Next Session
Antonela es principiante: de vos, simple, un paso por vez, desde el celular. Modelo de referencia: `la-maquinaria-maribel-zoeller` (solo leer).
