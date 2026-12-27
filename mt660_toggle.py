#!/usr/bin/env python3
import json
import sys

CONFIG_PATH = "/etc/mt660-display.json"
SOURCES = ("cpu", "gpu", "hybrid")

try:
    with open(CONFIG_PATH, "r") as f:
        cfg = json.load(f)
except Exception:
    cfg = {"fahrenheit": False, "percent": False, "source": "cpu"}

# Normalize old config keys if present
cfg.pop("gpu", None)
cfg.setdefault("fahrenheit", False)
cfg.setdefault("percent", False)
cfg.setdefault("source", "cpu")

mode = sys.argv[1] if len(sys.argv) > 1 else "metric"
action = sys.argv[2].lower() if len(sys.argv) > 2 else "toggle"

if mode == "temp":
    if action in ("on", "true", "1", "f"):
        cfg["fahrenheit"] = True
    elif action in ("off", "false", "0", "c"):
        cfg["fahrenheit"] = False
    else:
        cfg["fahrenheit"] = not cfg["fahrenheit"]

elif mode == "metric":
    if action in ("on", "true", "1", "pct", "percent"):
        cfg["percent"] = True
    elif action in ("off", "false", "0", "w", "watts"):
        cfg["percent"] = False
    else:
        cfg["percent"] = not cfg["percent"]

elif mode == "source":
    if action in SOURCES:
        cfg["source"] = action
    elif action == "on":
        cfg["source"] = "gpu"
    elif action == "off":
        cfg["source"] = "cpu"
    else:
        cur = cfg["source"]
        cfg["source"] = SOURCES[(SOURCES.index(cur) + 1) % len(SOURCES)] if cur in SOURCES else "cpu"

with open(CONFIG_PATH, "w") as f:
    json.dump(cfg, f)
