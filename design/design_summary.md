# Design Summary: Bienestar y belleza (Antonela, Trelew)

Estado: plan aprobado por Guada (30/11/2026). M0 en marcha: adaptador, base local, cola de aprobaciones y Orquestador hechos (38 pruebas). Falta que Antonela vea el plan y conteste `planning/questions.md`.

## Qué es
Sistema de agentes para una estética de 2 personas. Ordena turnos y señas, contesta WhatsApp también fuera de horario, y después suma contenido, web y fidelización. Todo se maneja desde el celular.

## Org chart
Antonela → Orquestador → Datos, Recepcionista, Agenda, Recordatorios (M1) · Contenido (M3) · Jefe de web + SEO + Actualización (M4) · Seguimiento, No vuelven, Reseñas (M5).

## Stack
- Backend Python 3 (FastAPI para la API). Panel HTML mobile-first.
- DB: Supabase (SQLite local con la misma estructura hasta tener la cuenta).
- Auth: JWT + bcrypt, un rol admin (Antonela).
- IA: adaptador `llm.py`, `mock` por defecto, proveedor PENDIENTE.
- Deploy: Docker + EasyPanel en Hostinger.

## Entidades
clientas, fichas, servicios, packs, pautas, horario, turnos, aprobaciones, actividad (`data_model.md`).

## Patrones clave
- El código calcula horarios y estados; la IA redacta.
- Todo lo que sale hacia una clienta pasa por aprobación.
- Solo Antonela confirma, mueve o cancela turnos y marca señas.
- No se borra nada. No se toca plata.
- Skills en `skills/<agente>/` para cada agente.
- Info del local (folleto: servicios, zonas, seguimiento): `Contexto/folleto-del-local.md`.

## Credential Map
- L1 (.env): `JWT_SECRET`, `ENCRYPTION_KEY`.
- L2 (deployment): `APP_ENV`, `APP_PORT`, URL pública.
- L3 (panel): key de IA, Supabase, WhatsApp.

## Canales
Antonela: panel en el celular (avisos: supuesto el panel). Clientas: WhatsApp de la estética, número nuevo (M2).

## Orden de construcción
IT-1, IT-2, IT-8 → UJ-1, UJ-2 → UJ-3 → UJ-4, UJ-5 → IT-5, IT-6, IT-7 (panel) → IT-4 Supabase, IT-3 → IT-9 WhatsApp → M3, M4, M5 → IT-10.

## Riesgos top
Mensaje mal enviado (aprobación), turno tocado sin ella (bloqueo en código), plata (no se toca), datos en GitHub (`data/` fuera de git), bloqueo de Meta (número nuevo).
