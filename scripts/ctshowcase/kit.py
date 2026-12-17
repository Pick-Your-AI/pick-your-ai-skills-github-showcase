"""The pinned Pick Your AI brand kit (vendored unchanged under assets/brand-kit/): resolve `kit:` colour references.

brand.yaml may name a kit colour instead of writing its value: `kit:palette.teal.950` or
`kit:themes.dark.--color-accent`. The value is read at load time from the vendored `tokens/tokens.flat.json`, whose
`version` must equal `brand_kit.version` in brand.yaml, so the config never keeps its own copy of the kit palette.
Resolved colours are written `#RRGGBB` in upper case, as every other colour in brand.yaml is.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .errors import ConfigError

KIT_NAME = "pick-your-ai-brand-kit"
PREFIX = "kit:"


def is_ref(value) -> bool:
    return isinstance(value, str) and value.startswith(PREFIX)


@lru_cache(maxsize=8)
def _load(path: str) -> dict:
    p = Path(path)
    if not p.is_file():
        raise ConfigError(f"brand kit tokens not found: {p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise ConfigError(f"brand kit tokens are not valid JSON: {p}: {exc}") from exc
    if not isinstance(data, dict) or data.get("kit") != KIT_NAME:
        raise ConfigError(f"{p} is not a {KIT_NAME} tokens.flat.json")
    return data


def load(root: Path, pin: dict | None) -> dict:
    """The vendored tokens.flat.json named by brand.yaml `brand_kit`, after checking its version against the pin."""
    if not pin:
        raise ConfigError("brand.yaml uses kit: colours but has no brand_kit pin")
    rel = pin.get("tokens")
    if not rel:
        raise ConfigError("brand_kit.tokens is not set")
    data = _load(str((root / rel).resolve()))
    if str(data.get("version")) != str(pin.get("version")):
        raise ConfigError(f"brand kit version drift: brand.yaml pins {pin.get('version')!r}, "
                          f"{rel} is {data.get('version')!r}")
    return data


def lookup(data: dict, ref: str) -> str:
    """`kit:palette.<hue>.<step>` or `kit:themes.<dark|light>.<--color-name>` -> '#RRGGBB'."""
    name = ref[len(PREFIX):]
    group, _, rest = name.partition(".")
    if group == "palette":
        value = (data.get("palette") or {}).get(rest)
    elif group == "themes":
        theme, _, var = rest.partition(".")
        value = ((data.get("themes") or {}).get(theme) or {}).get(var)
    else:
        value = None
    if not isinstance(value, str) or len(value) != 7 or not value.startswith("#"):
        raise ConfigError(f"unknown brand kit colour {ref!r} (kit {data.get('version')})")
    return value.upper()


def resolve(obj, data: dict):
    """A copy of obj with every `kit:` string replaced by its colour."""
    if isinstance(obj, dict):
        return {k: resolve(v, data) for k, v in obj.items()}
    if isinstance(obj, list):
        return [resolve(v, data) for v in obj]
    return lookup(data, obj) if is_ref(obj) else obj


def has_ref(obj) -> bool:
    if isinstance(obj, dict):
        return any(has_ref(v) for v in obj.values())
    if isinstance(obj, list):
        return any(has_ref(v) for v in obj)
    return is_ref(obj)
