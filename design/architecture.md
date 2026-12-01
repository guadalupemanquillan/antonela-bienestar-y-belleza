# System Architecture

## Overview

```
Antonela (celular) --panel mobile--> API --> Orquestador --> [Datos | Recepcionista | Agenda | Recordatorios | ...]
Clientas --WhatsApp (webhook de Meta, M2)--> API --> Orquestador --> Recepcionista / Agenda
Agentes --> cola de aprobaciones --> Antonela aprueba en el celular --> envío por WhatsApp
Agentes --> Adaptador de modelo (config) --> proveedor de IA
Datos: Supabase (SQLite local con la misma estructura hasta tener la cuenta)
```

## Module Structure
- `backend/app/llm.py` adaptador · `config.py` · `storage.py` (local / Supabase) · `skills.py` · `orchestrator.py` · `approvals.py` (cola) · `agents/` (uno por archivo) · `cli.py` (pruebas) · `api.py` (FastAPI) · `auth.py` · `credentials.py`.
- `skills/<agente>/`: manual de cada agente.
- `backend/supabase/schema.sql`: tablas.
- `frontend/`: panel mobile-first.

## Technology Choices
Ver `stack_selection.md`.

## Credential Level Mapping
- **Level 1 (.env):** `JWT_SECRET`, `ENCRYPTION_KEY`.
- **Level 2 (deployment):** `APP_ENV`, `APP_PORT`, URL pública (para el webhook de Meta).
- **Level 3 (panel, cifrado):** key del proveedor de IA, Supabase URL + key, WhatsApp (token, phone id, verify token).

## Model Provider Layer (Rule 9)
- **Adapter:** `llm.py` (`LLM.complete`). Ningún agente llama a un SDK directo.
- **Config:** `config/agents.json` → `{provider, model, base_url, api_key_env}`; modelo por agente opcional.
- **Providers:** `mock` y `openai_compatible` (OpenAI, Google, Anthropic, OpenRouter, Ollama por endpoint compatible; verificar el base_url vigente en la documentación oficial).
- **Swap touches:** solo la config. No las skills, ni los datos, ni las integraciones.
- **Swap test (IT-3):** los mismos 3 pedidos con dos proveedores, cambiando solo la config.
