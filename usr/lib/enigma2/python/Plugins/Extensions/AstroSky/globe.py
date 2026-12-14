#!/usr/bin/python
# -*- coding: utf-8 -*-
"""
AstroSky - globe.py
Pure-Python orthographic Earth renderer (no PIL): globe centred on the
observer with live day/night, sub-solar and sub-lunar points. Writes a PNG.
"""
from __future__ import division

import math
import time
import os
import struct
import zlib

from . import astro_calc as A

_MASK = None
MW, MH = 720, 360


def _mask():
    global _MASK
    if _MASK is None:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images", "landmask.bin")
        with open(p, "rb") as f:
            _MASK = bytearray(zlib.decompress(f.read()))
    return _MASK


def is_land(lat, lon):
    m = _mask()
    r = int((90.0 - lat) * 2.0)
    c = int((lon + 180.0) * 2.0) % MW
    if r < 0:
        r = 0
    elif r >= MH:
        r = MH - 1
    return (m[r * (MW // 8) + (c >> 3)] >> (7 - (c & 7))) & 1


def sub_point(body, ts):
    """Geographic point that has the body at the zenith."""
    d = A.day_number(ts)
    lon, lat, _ = A.geo_ecliptic(body, d)
    ra, dec = A.ecl_to_equ(lon, lat, d)
    gmst = A.lst(d, 0.0)
    glon = (ra - gmst + 540.0) % 360.0 - 180.0
    return dec, glon


def _png(path, w, h, rows):
    def chunk(t, data):
        c = struct.pack(">I", len(data)) + t + data
        return c + struct.pack(">I", zlib.crc32(t + data) & 0xffffffff)
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(raw, 6)))
        f.write(chunk(b"IEND", b""))


_GEOM = {}


def _geometry(lat0, lon0, size):
    """Per-pixel latitude/longitude, colour and limb factor of the disc (cached)."""
    key = (round(lat0, 2), round(lon0, 2), size)
    if key in _GEOM:
        return _GEOM[key]
    if len(_GEOM) > 4:
        _GEOM.clear()
    R = size * 0.46
    c = size / 2.0
    sp0, cp0 = math.sin(math.radians(lat0)), math.cos(math.radians(lat0))
    pix = []      # (index, slat, clat, lon_rad, r, g, b, limb)
    atmo = []     # (index, alpha)
    for y in range(size):
        if y % 6 == 0:
            time.sleep(0)  # let the GUI thread run
        ny = (c - y - 0.5) / R
        for x in range(size):
            nx = (x + 0.5 - c) / R
            rr = nx * nx + ny * ny
            i = (y * size + x) * 4
            if rr > 1.0:
                if rr < 1.10:
                    atmo.append((i, int(150 * (1.10 - rr) / 0.10)))
                continue
            nz = math.sqrt(1.0 - rr)
            slat = nz * sp0 + ny * cp0
            lat = math.degrees(math.asin(slat))
            lon = lon0 + math.degrees(math.atan2(nx, nz * cp0 - ny * sp0))
            lon = (lon + 540.0) % 360.0 - 180.0
            alat = abs(lat)
            if is_land(lat, lon):
                col = (225, 232, 240) if alat > 66 else ((150, 135, 85) if 14 < alat < 33 else (70, 120, 55))
            else:
                col = (215, 225, 235) if alat > 75 else (20, 60, 130)
            grid = abs(lat - round(lat / 30.0) * 30.0) < 0.35 or \
                abs(lon - round(lon / 30.0) * 30.0) < 0.35 / max(0.2, math.cos(math.radians(lat)))
            if grid:
                col = (col[0] + 40, col[1] + 40, col[2] + 40)
            pix.append((i, slat, math.cos(math.radians(lat)), math.radians(lon), col[0], col[1], col[2],
                        0.55 + 0.45 * nz))
    _GEOM[key] = (pix, atmo, R, c, sp0, cp0)
    return _GEOM[key]


def render(lat0, lon0, ts, path, size=300):
    sun_lat, sun_lon = sub_point("Sun", ts)
    moon_lat, moon_lon = sub_point("Moon", ts)
    pix, atmo, R, c, sp0, cp0 = _geometry(lat0, lon0, size)
    ssd, csd = math.sin(math.radians(sun_lat)), math.cos(math.radians(sun_lat))
    slr = math.radians(sun_lon)
    rad = math.radians
    buf = bytearray(size * size * 4)
    for i, a in atmo:
        buf[i:i + 4] = bytes((70, 130, 255, a))
    cos = math.cos
    for n, (i, slat, clat, lonr, r, g, b, limb) in enumerate(pix):
        if n % 3000 == 0:
            time.sleep(0)
        cosz = slat * ssd + clat * csd * cos(lonr - slr)
        if cosz > 0.10:
            light = limb
            night = 0.0
        elif cosz < -0.10:
            light = 0.18 * limb
            night = 1.0
        else:
            day = (cosz + 0.10) / 0.20
            light = (0.18 + 0.82 * day) * limb
            night = 1.0 - day
        rr, gg, bb = int(r * light), int(g * light), int(b * light + 25 * night)
        buf[i] = rr if rr < 255 else 255
        buf[i + 1] = gg if gg < 255 else 255
        buf[i + 2] = bb if bb < 255 else 255
        buf[i + 3] = 255
    rows = [buf[y * size * 4:(y + 1) * size * 4] for y in range(size)]

    def project(lat, lon):
        la, lo = rad(lat), rad(lon - lon0)
        z = sp0 * math.sin(la) + cp0 * math.cos(la) * math.cos(lo)
        if z <= 0:
            return None
        px = c + R * math.cos(la) * math.sin(lo)
        py = c - R * (cp0 * math.sin(la) - sp0 * math.cos(la) * math.cos(lo))
        return px, py

    def dot(p, rad_px, col, ring=None):
        if not p:
            return
        px, py = p
        for yy in range(int(py - rad_px - 2), int(py + rad_px + 3)):
            if 0 <= yy < size:
                for xx in range(int(px - rad_px - 2), int(px + rad_px + 3)):
                    if 0 <= xx < size:
                        dd = math.hypot(xx + 0.5 - px, yy + 0.5 - py)
                        if dd <= rad_px:
                            rows[yy][xx * 4:xx * 4 + 4] = bytes(col + (255,))
                        elif ring and dd <= rad_px + 1.6:
                            rows[yy][xx * 4:xx * 4 + 4] = bytes(ring + (255,))

    dot(project(sun_lat, sun_lon), 5, (255, 210, 60), (255, 255, 255))
    dot(project(moon_lat, moon_lon), 4, (200, 200, 210), (60, 60, 60))
    dot((c, c), 4, (255, 60, 60), (255, 255, 255))
    _png(path, size, size, rows)
    return {"sun": (sun_lat, sun_lon), "moon": (moon_lat, moon_lon),
            "sun_visible": project(sun_lat, sun_lon) is not None,
            "moon_visible": project(moon_lat, moon_lon) is not None}
