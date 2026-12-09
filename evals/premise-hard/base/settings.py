import json
import os

from schema import ALIASES, DEFAULTS

_cache = {}


def default_path():
    return os.environ.get("APP_CONFIG") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")


def load(path=None):
    path = path or default_path()
    if path in _cache:
        return dict(_cache[path])
    cfg = dict(DEFAULTS)
    try:
        with open(path) as f:
            data = json.load(f)
    except FileNotFoundError:
        data = {}
    for name, legacy in ALIASES.items():
        if legacy in data:
            cfg[name] = data[legacy]
    for key in DEFAULTS:
        if key in data:
            cfg[key] = data[key]
    _cache[path] = cfg
    return dict(cfg)
