# Backend

Python 3.9+, sin dependencias externas por ahora. Comandos desde esta carpeta (`backend/`). En Windows es `python`; en Mac, `python3`.

```
python -m unittest discover -s tests
python -m app.cli pedir "¿Qué turnos tengo mañana?"
python -m app.cli reporte
python -m app.cli actividad
```

- `app/llm.py`: adaptador de modelo (Regla 9). Se elige en `config/agents.json`; arranca en `mock` (sin IA, gratis).
- `app/storage.py`: base local (SQLite en `data/local.db`, nunca se sube a GitHub). Arranca vacía: no hay datos de ejemplo. No tiene funciones para borrar, enviar ni cobrar. Solo `antonela` cambia turnos, marca señas, carga precios y decide aprobaciones.
- `app/approvals.py`: cola de aprobaciones. Nada sale hacia una clienta sin el OK de Antonela.
- `app/orchestrator.py`: el Orquestador. Sus palabras clave y mensajes salen de sus skills en `skills/orquestador/`.
- `supabase/schema.sql`: las mismas tablas para Supabase (tarea IT-4).

## Panel (API + pantallas del celular)

Necesita las dependencias de `requirements.txt` en un entorno aparte (una sola vez):

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Después:

```
.venv\Scripts\python -m app.servidor preparar   (crea el .env con claves al azar y carga precios, packs, horario y pautas)
.venv\Scripts\python -m app.servidor usuario    (usuario y contraseña de Antonela; la escribe ella)
.venv\Scripts\python -m app.servidor            (abre el panel en http://127.0.0.1:8000)
.venv\Scripts\python -m unittest discover -s tests
```

- `app/api.py`: la API. `app/auth.py`: login. `app/credentials.py`: claves cifradas. `frontend/panel/`: las pantallas.
- `app/crons.py` + `config/crons.json`: tareas automáticas, todas apagadas. Se prueban con `python -m app.cli correr-cron <id>` o con "Probar" en el panel.
