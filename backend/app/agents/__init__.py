"""Agentes especialistas ya armados. Cada uno tiene `atender(texto, ahora) -> respuesta para Antonela`.

Se activan con "construido": true en config/agents.json. Se suman de a uno.
"""
from .actualizacion_web import ActualizacionWeb
from .contenido import Contenido
from .jefe_web import JefeWeb

REGISTRO = {
    "actualizacion_web": ActualizacionWeb,
    "jefe_web": JefeWeb,
    "contenido": Contenido,
}
