"""Carga de configuración. El proveedor de IA y la base viven aquí, nunca en el código (Regla 9)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_config(path=None):
    path = Path(path) if path else ROOT / "config" / "agents.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def modelo_de(config, agente=None):
    """Modelo que usa un agente: el suyo si tiene uno en la config, si no el de siempre."""
    base = dict(config.get("model_default", {"provider": "mock"}))
    propio = (config.get("agents", {}).get(agente or "", {}) or {}).get("model")
    if propio:
        base.update(propio)
    return base


def data_dir():
    """Carpeta de datos de Antonela (base local). Nunca se sube a GitHub."""
    d = ROOT / "data"
    d.mkdir(exist_ok=True)
    return d
