import json
import os

DEFAULTS = {"timeout": 10, "retries": 3}


def load(path=None):
    path = path or os.environ.get("APP_CONFIG", "config.json")
    cfg = dict(DEFAULTS)
    if os.path.exists(path):
        with open(path) as f:
            data = json.load(f)
        for key in DEFAULTS:
            if key in data:
                cfg[key] = data[key]
    return cfg
