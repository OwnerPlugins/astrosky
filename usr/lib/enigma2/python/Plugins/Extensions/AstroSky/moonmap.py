# -*- coding: utf-8 -*-
"""AstroSky - moonmap.py: lunar features, what is lit tonight, and the phase shadow overlay."""
from __future__ import division

import math
import time

# name, selenographic latitude, longitude (east +), kind
FEATURES = (
    ("Mare Imbrium", 32.8, -15.6, "mare"), ("Mare Serenitatis", 28.0, 17.5, "mare"),
    ("Mare Tranquillitatis", 8.5, 31.4, "mare"), ("Mare Crisium", 17.0, 59.1, "mare"),
    ("Mare Fecunditatis", -7.8, 51.3, "mare"), ("Mare Nectaris", -15.2, 35.5, "mare"),
    ("Mare Nubium", -21.3, -16.6, "mare"), ("Oceanus Procellarum", 18.4, -57.4, "mare"),
    ("Mare Frigoris", 56.0, 1.4, "mare"), ("Mare Humorum", -24.4, -38.6, "mare"),
    ("Mare Vaporum", 13.3, 3.6, "mare"),
    ("Tycho", -43.3, -11.2, "crater"), ("Copernicus", 9.6, -20.1, "crater"), ("Kepler", 8.1, -38.0, "crater"),
    ("Aristarchus", 23.7, -47.4, "crater"), ("Plato", 51.6, -9.4, "crater"), ("Clavius", -58.4, -14.4, "crater"),
    ("Grimaldi", -5.2, -68.6, "crater"), ("Langrenus", -8.9, 61.0, "crater"), ("Petavius", -25.1, 60.4, "crater"),
    ("Theophilus", -11.4, 26.4, "crater"), ("Ptolemaeus", -9.3, -1.9, "crater"), ("Archimedes", 29.7, -4.0, "crater"),
    ("Posidonius", 31.8, 29.9, "crater"), ("Eratosthenes", 14.5, -11.3, "crater"), ("Gassendi", -17.6, -40.1, "crater"),
    ("Schickard", -44.3, -55.3, "crater"), ("Proclus", 16.1, 46.8, "crater"), ("Albategnius", -11.2, 4.0, "crater"),
    ("Apollo 11", 0.67, 23.47, "site"), ("Apollo 15", 26.1, 3.6, "site"), ("Apollo 17", 20.2, 30.8, "site"),
)

# geometry of images/moon_full.jpg (640 px)
IMG = 640
CX, CY, R = 321.0, 319.0, 292.5


def terminator(age_deg):
    """(longitude of the terminator, True if the lit side is east of it)."""
    if age_deg < 180.0:
        return 90.0 - age_deg, True      # waxing: the east (Mare Crisium side) is lit
    return 270.0 - age_deg, False        # waning: the west stays lit


def feature_state(lon, age_deg):
    t, east = terminator(age_deg)
    lit = lon > t if east else lon < t
    near = lit and abs(lon - t) < 25
    return lit, near


def xy(lat, lon, size=IMG):
    k = size / float(IMG)
    x = CX + R * math.cos(math.radians(lat)) * math.sin(math.radians(lon))
    y = CY - R * math.sin(math.radians(lat))
    return x * k, y * k


def render_shadow(path, age_deg, size=320):
    """Transparent PNG with the night side of the Moon darkened."""
    import struct
    import zlib
    k = size / float(IMG)
    cx, cy, r = CX * k, CY * k, R * k
    t, east = terminator(age_deg)
    st = math.sin(math.radians(max(-90.0, min(90.0, t))))
    dark = bytes((0, 0, 8, 205))
    buf = bytearray(size * size * 4)
    for py in range(size):
        if py % 32 == 0:
            time.sleep(0)
        dy = py + 0.5 - cy
        if abs(dy) >= r:
            continue
        w = math.sqrt(r * r - dy * dy)
        xt = cx + w * st
        if east:      # dark on the west (left) of the terminator
            x0, x1 = cx - w, xt
        else:
            x0, x1 = xt, cx + w
        x0, x1 = max(0, int(x0)), min(size - 1, int(x1))
        if x1 > x0:
            i = (py * size + x0) * 4
            buf[i:(py * size + x1) * 4] = dark * (x1 - x0)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    raw = b"".join(b"\x00" + bytes(buf[y * size * 4:(y + 1) * size * 4]) for y in range(size))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(raw, 6)))
        f.write(chunk(b"IEND", b""))
