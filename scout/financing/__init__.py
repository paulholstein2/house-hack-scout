"""Registry: name -> module."""
from . import fha

REGISTRY = {"fha": fha}


def get(name: str):
    try:
        return REGISTRY[name]
    except KeyError:
        raise ValueError(f"unknown financing '{name}'; available: {', '.join(REGISTRY)}")
