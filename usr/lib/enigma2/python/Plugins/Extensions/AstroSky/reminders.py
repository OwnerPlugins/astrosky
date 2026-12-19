# -*- coding: utf-8 -*-
"""Reminders for sky events, satellite passes, eclipses and launches (saved in /etc/enigma2)."""
import json
import os
import time

PATH = "/etc/enigma2/AstroSky_reminders.json"
_DATA = {"list": None}


def _load():
    if _DATA["list"] is None:
        try:
            with open(PATH) as f:
                _DATA["list"] = [r for r in json.load(f) if r.get("ts", 0) > time.time() - 3600]
        except Exception:
            _DATA["list"] = []
    return _DATA["list"]


def _save():
    try:
        tmp = PATH + ".tmp"
        with open(tmp, "w") as f:
            json.dump(_DATA["list"], f)
        os.rename(tmp, PATH)
    except Exception:
        pass


def items():
    return sorted(_load(), key=lambda r: r["ts"])


def has(key):
    return any(r["key"] == key for r in _load())


def toggle(key, ts, text):
    """Add or remove a reminder; returns True when it is now set."""
    lst = _load()
    for r in lst:
        if r["key"] == key:
            lst.remove(r)
            _save()
            return False
    lst.append({"key": key, "ts": float(ts), "text": text})
    _save()
    return True


def due(lead):
    """Reminders whose time minus lead seconds has come: removed from the list and returned."""
    now = time.time()
    lst = _load()
    out = [r for r in lst if r["ts"] - lead <= now]
    if out:
        for r in out:
            lst.remove(r)
        _save()
    return [r for r in out if r["ts"] > now - 1800]  # skip the ones missed long ago (receiver off)
