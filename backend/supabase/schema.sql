-- Tablas de Bienestar y belleza para Supabase (tarea IT-4).
-- Misma estructura que la base local (backend/app/storage.py).
-- Se pega en Supabase > SQL Editor cuando Antonela tenga su cuenta.
-- PENDIENTE DE PROBAR en un proyecto real de Supabase.
-- PENDIENTE: campos de la ficha (pregunta 5) y duraciones de los servicios (pregunta 2).
-- No se crea ninguna regla ni función para borrar: nada se borra.

create table if not exists clientas (
    id bigint generated always as identity primary key,
    nombre text not null default '',
    telefono text not null default '',
    telefono_clave text not null unique,
    origen text not null default '',
    fecha_alta date not null default current_date,
    ultima_visita date,
    creado timestamptz not null default now(),
    actualizado timestamptz not null default now()
);

create table if not exists fichas (
    id bigint generated always as identity primary key,
    clienta_id bigint not null unique references clientas (id),
    tratamientos text not null default '',
    notas text not null default '',
    creado timestamptz not null default now(),
    actualizado timestamptz not null default now()
);

create table if not exists servicios (
    id bigint generated always as identity primary key,
    nombre text not null unique,
    precio integer check (precio is null or precio >= 0),
    duracion_min integer check (duracion_min is null or duracion_min > 0),
    volver_cada_dias integer check (volver_cada_dias is null or volver_cada_dias > 0),
    activo boolean not null default true,
    creado timestamptz not null default now(),
    actualizado timestamptz not null default now()
);

create table if not exists packs (
    id bigint generated always as identity primary key,
    servicio_id bigint not null references servicios (id),
    sesiones integer not null check (sesiones in (4, 8)),
    descuento_pct integer not null check (descuento_pct between 0 and 100),
    activo boolean not null default true,
    unique (servicio_id, sesiones)
);

create table if not exists pautas (
    tema text primary key check (tema in ('sena', 'cancelacion', 'cambios', 'llegadas_tarde', 'otra')),
    texto text not null,
    actualizado timestamptz not null default now()
);

create table if not exists horario (
    dia_semana integer primary key check (dia_semana between 0 and 6),
    desde time not null,
    hasta time not null
);

create table if not exists turnos (
    id bigint generated always as identity primary key,
    clienta_id bigint not null references clientas (id),
    servicio_id bigint not null references servicios (id),
    inicio timestamptz not null,
    estado text not null default 'pendiente'
        check (estado in ('pendiente', 'confirmado', 'movido', 'cancelado', 'ausente')),
    sena text not null default 'pendiente' check (sena in ('pendiente', 'recibida')),
    confirmo_clienta boolean not null default false,
    creado_por text not null,
    creado timestamptz not null default now(),
    actualizado timestamptz not null default now()
);
create index if not exists idx_turnos_inicio on turnos (inicio);

create table if not exists aprobaciones (
    id bigint generated always as identity primary key,
    agente text not null,
    clienta_id bigint references clientas (id),
    tipo text not null default 'mensaje' check (tipo in ('mensaje', 'web', 'instagram')),
    borrador text not null,
    texto_final text,
    estado text not null default 'esperando' check (estado in ('esperando', 'aprobado', 'descartado')),
    creado timestamptz not null default now(),
    decidido timestamptz,
    decidido_por text
);
create index if not exists idx_aprobaciones_estado on aprobaciones (estado);

create table if not exists bloqueos (
    id bigint generated always as identity primary key,
    fecha date not null,
    desde time,
    hasta time,
    motivo text not null default '',
    activo boolean not null default true,
    creado_por text not null,
    creado timestamptz not null default now(),
    actualizado timestamptz not null default now()
);
create index if not exists idx_bloqueos_fecha on bloqueos (fecha);

create table if not exists novedades (
    id bigint generated always as identity primary key,
    texto text not null,
    aprobacion_id bigint references aprobaciones (id),
    clase text not null default 'novedad' check (clase in ('novedad', 'promo')),
    vence date,
    activo boolean not null default true,
    publicada timestamptz not null default now(),
    actualizado timestamptz not null default now()
);

create table if not exists borradores_web (
    aprobacion_id bigint primary key references aprobaciones (id),
    clase text not null default 'novedad' check (clase in ('novedad', 'promo')),
    vence date
);

-- Piezas de contenido para Instagram (UJ-7 y UJ-17): lo que propuso el equipo de contenido, para no repetir temas.
-- datos: las placas del carrusel y la foto (nunca datos de clientas).
create table if not exists piezas_contenido (
    id bigint generated always as identity primary key,
    fecha date not null,
    tema text not null,
    titulo text not null,
    pilar text not null default '',
    molde text not null default '',
    formato text not null check (formato in ('carrusel', 'reel', 'reel_texto', 'video_hablado')),
    origen text not null check (origen in ('banco', 'ia')),
    aprobacion_id bigint references aprobaciones (id),
    creado timestamptz not null default now(),
    datos jsonb not null default '{}'::jsonb
);
create index if not exists idx_piezas_fecha on piezas_contenido (fecha);
-- Si la tabla ya existía de antes (UJ-7): sumar los formatos nuevos y la columna datos sin perder nada.
alter table piezas_contenido add column if not exists datos jsonb not null default '{}'::jsonb;
alter table piezas_contenido drop constraint if exists piezas_contenido_formato_check;
alter table piezas_contenido add constraint piezas_contenido_formato_check
    check (formato in ('carrusel', 'reel', 'reel_texto', 'video_hablado'));

create table if not exists usuarios (
    usuario text primary key,
    contrasena_hash text not null,
    rol text not null default 'admin' check (rol in ('admin')),
    creado timestamptz not null default now()
);

create table if not exists credenciales (
    nombre text primary key,
    valor_cifrado text not null,
    actualizada timestamptz not null default now()
);

create table if not exists crons_corridas (
    id bigint generated always as identity primary key,
    cron_id text not null,
    fecha timestamptz not null default now(),
    turno_del_dia text not null,
    a_mano boolean not null default false,
    estado text not null check (estado in ('ok', 'salteado', 'error')),
    resumen text not null default ''
);
create index if not exists idx_crons_corridas on crons_corridas (cron_id, turno_del_dia);

create table if not exists ajustes (
    clave text primary key,
    valor jsonb not null,
    actualizado timestamptz not null default now()
);

-- Gift cards (DEC-12): se pagan en Mercado Pago Checkout Pro. Solo pasan a 'pagada'
-- después de preguntarle a MP por el pago. Acá no hay nada para devolver ni mover plata.
create table if not exists gift_cards (
    id bigint generated always as identity primary key,
    codigo text not null unique,
    token text not null unique,
    de_nombre text not null,
    para_nombre text not null,
    mensaje text not null default '',
    opcion text not null,
    monto integer not null check (monto > 0),
    contacto text not null,
    modo text not null check (modo in ('prueba', 'real')),
    vigencia_meses integer not null,
    estado text not null default 'pendiente' check (estado in ('pendiente', 'pagada', 'canjeada', 'vencida')),
    mp_preferencia text not null default '',
    mp_pago_id text unique,
    mp_estado text not null default '',
    creada timestamptz not null default now(),
    pagada timestamptz,
    vence date,
    canjeada timestamptz
);
create index if not exists idx_gift_cards_estado on gift_cards (estado);

create table if not exists actividad (
    id bigint generated always as identity primary key,
    fecha timestamptz not null default now(),
    actor text not null,
    accion text not null,
    referencia text not null default ''
);

-- Solo el servidor (con la clave de servicio) lee y escribe. Nadie desde afuera.
alter table clientas enable row level security;
alter table fichas enable row level security;
alter table servicios enable row level security;
alter table packs enable row level security;
alter table pautas enable row level security;
alter table horario enable row level security;
alter table turnos enable row level security;
alter table aprobaciones enable row level security;
alter table bloqueos enable row level security;
alter table novedades enable row level security;
alter table borradores_web enable row level security;
alter table piezas_contenido enable row level security;
alter table usuarios enable row level security;
alter table credenciales enable row level security;
alter table crons_corridas enable row level security;
alter table ajustes enable row level security;
alter table gift_cards enable row level security;
alter table actividad enable row level security;
