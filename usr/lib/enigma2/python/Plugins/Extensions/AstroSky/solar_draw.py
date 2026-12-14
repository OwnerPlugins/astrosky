#!/usr/bin/python
# -*- coding: utf-8 -*-
"""
AstroSky - solar_draw.py
Navigable solar-system map: 8 zoom levels (5 = whole system), panning,
orbits/belts/heliopause drawn at run time in pure Python (PNG, no PIL),
small bodies from orbital elements, lines of sight and night sector.
"""
from __future__ import division

import math
import time
import struct
import zlib

from . import astro_calc as A

MAP = 860           # map size in FHD pixels
HALF = MAP / 2.0
RMAX = 418.0

# name, kind ("log"/"lin"), radius in AU shown at RMAX
LEVELS = (
    ("Inner Oort cloud and Sedna", "log", 1000.0),
    ("Heliopause and Voyager probes", "log", 200.0),
    ("Kuiper belt and dwarf planets", "log", 90.0),
    ("Up to Pluto", "log", 50.0),
    ("Whole planetary system", "log", 31.0),
    ("Up to Jupiter", "lin", 5.8),
    ("Inner planets", "lin", 1.8),
    ("Close-up", "lin", 0.6),
)
DEFAULT_LEVEL = 4   # index -> "zoom 5"
R0 = 0.25           # log-scale knee (AU)

PLANET_COL = {"Mercury": (150, 140, 130), "Venus": (200, 180, 120), "Earth": (80, 140, 230),
              "Mars": (200, 90, 60), "Jupiter": (200, 160, 110), "Saturn": (200, 180, 110),
              "Uranus": (110, 200, 200), "Neptune": (90, 120, 230)}

# Spacecraft: ecliptic lon/lat of travel direction, distance (AU) at epoch year, AU/year
PROBES = (("Voyager 1", 255.0, 35.0, 2025.0, 166.4, 3.57),
          ("Voyager 2", 290.0, -34.0, 2025.0, 138.9, 3.21),
          ("New Horizons", 292.0, 2.0, 2025.0, 61.5, 2.90))


def rho(r, level):
    name, kind, lim = LEVELS[level]
    if kind == "log":
        return RMAX * math.log(1.0 + r / R0) / math.log(1.0 + lim / R0)
    return RMAX * r / lim


def xy(lon, r, level, pan=(0.0, 0.0)):
    p = rho(r, level)
    return (HALF + pan[0] + p * math.cos(math.radians(lon)),
            HALF + pan[1] - p * math.sin(math.radians(lon)))


def on_map(x, y, margin=0):
    return -margin <= x <= MAP + margin and -margin <= y <= MAP + margin


def probe_pos(p, year):
    name, lon, lat, y0, r0, v = p
    return lon, r0 + v * (year - y0)


# ------------------------------------------------------------ small bodies
def kepler_helio(el, d):
    """Heliocentric ecliptic lon (deg), r (AU) and xyz from SBDB elements."""
    jd = d + 2451543.5
    a, e = el["a"], el["e"]
    n = 0.9856076686 / (a ** 1.5)
    M = el["ma"] + n * (jd - el["epoch"])
    E = A._kepler(M, e) if e < 0.9 else _kepler_hi(M, e)
    xv = a * (A.cosd(E) - e)
    yv = a * math.sqrt(1 - e * e) * A.sind(E)
    v = A.atan2d(yv, xv)
    r = math.hypot(xv, yv)
    N, i, w = el["om"], el["i"], el["w"]
    vw = v + w
    x = r * (A.cosd(N) * A.cosd(vw) - A.sind(N) * A.sind(vw) * A.cosd(i))
    y = r * (A.sind(N) * A.cosd(vw) + A.cosd(N) * A.sind(vw) * A.cosd(i))
    z = r * A.sind(vw) * A.sind(i)
    return A.rev(A.atan2d(y, x)), r, (x, y, z)


def _kepler_hi(M, e):
    M = math.radians(A.rev(M))
    E = M if e < 0.8 else math.pi
    for _ in range(50):
        dE = (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
        E -= dE
        if abs(dE) < 1e-9:
            break
    return math.degrees(E)


def small_body_info(el, d):
    lon, r, (x, y, z) = kepler_helio(el, d)
    slon, sr, xs, ys = A.sun_ecliptic(d)
    gx, gy, gz = x + xs, y + ys, z
    delta = math.sqrt(gx * gx + gy * gy + gz * gz)
    mag = el.get("H", 10) + 5 * math.log10(max(r * delta, 1e-6))
    glon = A.rev(A.atan2d(gy, gx))
    elong = A.rev(glon - slon)
    elong = elong if elong < 180 else elong - 360
    return {"lon": lon, "r": r, "delta": delta, "mag": mag, "elong": elong}


def ellipse_points(a, e, N, i, w, level, pan, steps=180):
    pts = []
    for k in range(steps + 1):
        E = 360.0 * k / steps
        xv = a * (A.cosd(E) - e)
        yv = a * math.sqrt(1 - e * e) * A.sind(E)
        v = A.atan2d(yv, xv)
        r = math.hypot(xv, yv)
        vw = v + w
        x = r * (A.cosd(N) * A.cosd(vw) - A.sind(N) * A.sind(vw) * A.cosd(i))
        y = r * (A.sind(N) * A.cosd(vw) + A.cosd(N) * A.sind(vw) * A.cosd(i))
        pts.append(xy(A.atan2d(y, x), r, level, pan))
    return pts


# ------------------------------------------------------------ canvas
class Canvas(object):
    def __init__(self, size, mapsize=MAP):
        self.s = size
        self.k = size / float(mapsize)
        self.buf = bytearray(size * size * 4)

    def px(self, x, y, col):
        x, y = int(x * self.k), int(y * self.k)
        if 0 <= x < self.s and 0 <= y < self.s:
            i = (y * self.s + x) * 4
            self.buf[i:i + 4] = col

    def line(self, x0, y0, x1, y1, col, dash=0, width=1):
        # skip segments entirely off the canvas
        lim = self.s / self.k
        if (x0 < 0 and x1 < 0) or (y0 < 0 and y1 < 0) or (x0 > lim and x1 > lim) or (y0 > lim and y1 > lim):
            return
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * self.k) + 1
        if n > 4000:
            n = 4000
        for j in range(n + 1):
            if dash and (j // dash) % 2:
                continue
            t = j / float(n)
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            self.px(x, y, col)
            if width > 1:
                self.px(x + 1 / self.k, y, col)
                self.px(x, y + 1 / self.k, col)

    def poly(self, pts, col, dash=0, width=1):
        for (a, b), (c, d) in zip(pts, pts[1:]):
            self.line(a, b, c, d, col, dash, width)

    def disc(self, cx, cy, r, col):
        k = self.k
        for yy in range(int((cy - r) * k), int((cy + r) * k) + 1):
            if 0 <= yy < self.s:
                dy = yy / k - cy
                if abs(dy) > r:
                    continue
                w = math.sqrt(r * r - dy * dy)
                x0, x1 = max(0, int((cx - w) * k)), min(self.s - 1, int((cx + w) * k))
                if x1 >= x0:
                    i = (yy * self.s + x0) * 4
                    self.buf[i:(yy * self.s + x1 + 1) * 4] = bytes(col) * (x1 - x0 + 1)

    def half_plane(self, ex, ey, nx, ny, col):
        """Fill canvas pixels p with (p-E).n > 0."""
        s, k = self.s, self.k
        row = bytes(col)
        for py in range(s):
            Y = (py + 0.5) / k
            if abs(nx) < 1e-9:
                if (Y - ey) * ny <= 0:
                    continue
                lo, hi = 0, s - 1
            else:
                x0 = (ex - (Y - ey) * ny / nx) * k
                lo, hi = (max(0, x0), s - 1) if nx > 0 else (0, min(s - 1, x0))
            lo, hi = int(max(0, lo)), int(min(s - 1, hi))
            if hi > lo:
                i = (py * s + lo) * 4
                self.buf[i:(py * s + hi) * 4] = row * (hi - lo)

    def save(self, path):
        s = self.s

        def chunk(t, data):
            c = struct.pack(">I", len(data)) + t + data
            return c + struct.pack(">I", zlib.crc32(t + data) & 0xffffffff)
        raw = bytearray()
        for y in range(s):
            if y % 64 == 0:
                time.sleep(0)
            raw += b"\x00" + self.buf[y * s * 4:(y + 1) * s * 4]
        with open(path, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n")
            f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", s, s, 8, 6, 0, 0, 0)))
            f.write(chunk(b"IDAT", zlib.compress(bytes(raw), 1)))
            f.write(chunk(b"IEND", b""))


# ------------------------------------------------------------ layers
def render_orbits(path, size, level, pan, d, smalls=()):
    """Static layer: orbits, belts, heliopause, Sun. Depends only on zoom and pan."""
    cv = Canvas(size)
    cx, cy = HALF + pan[0], HALF + pan[1]
    lim = LEVELS[level][2]
    # belts as dotted rings (deterministic pseudo-random)
    seed = 12345

    def rnd():
        nonlocal_seed[0] = (nonlocal_seed[0] * 1103515245 + 12345) & 0x7fffffff
        return nonlocal_seed[0] / 2147483647.0
    nonlocal_seed = [seed]
    for (r1, r2, n, col) in ((2.2, 3.3, 1800, (130, 118, 100, 255)), (30.0, 50.0, 1400, (110, 120, 150, 255))):
        if rho(r1, level) > 2 * MAP:
            continue
        for _ in range(n):
            r = r1 + (r2 - r1) * rnd()
            a = 2 * math.pi * rnd()
            p = rho(r, level)
            cv.px(cx + p * math.cos(a), cy - p * math.sin(a), col)
    # heliopause and termination shock
    for rr, col in ((94.0, (120, 110, 160, 200)), (121.0, (160, 130, 200, 230))):
        if rr <= lim * 1.5:
            p = rho(rr, level)
            pts = [(cx + p * math.cos(math.radians(t)), cy - p * math.sin(math.radians(t))) for t in range(0, 361, 2)]
            cv.poly(pts, col, dash=6)
    # planet orbits
    for b, col in PLANET_COL.items():
        N, i, w, a, e, M = A._elements("Sun" if b == "Earth" else b, d)
        if b == "Earth":
            pts = []
            for k in range(181):
                E = 2.0 * k
                xv = a * (A.cosd(E) - e)
                yv = a * math.sqrt(1 - e * e) * A.sind(E)
                pts.append(xy(A.atan2d(yv, xv) + w + 180.0, math.hypot(xv, yv), level, pan))
        else:
            pts = ellipse_points(a, e, N, i, w, level, pan)
        if rho(a * (1 - e), level) < 2:
            continue
        cv.poly(pts, col + (190,), width=2)
    # small bodies (asteroids, dwarf planets)
    for el in smalls:
        if rho(el["a"] * (1 - el["e"]), level) > 3 * MAP:
            continue
        cv.poly(ellipse_points(el["a"], el["e"], el["om"], el["i"], el["w"], level, pan, 240),
                (150, 140, 120, 150), dash=3)
    # the Sun
    sr = max(4.0, min(22.0, rho(0.02, level)))
    cv.disc(cx, cy, sr + 3, (255, 160, 40, 90))
    cv.disc(cx, cy, sr, (255, 214, 90, 255))
    # 1 AU scale bar for linear levels
    if LEVELS[level][1] == "lin":
        L = rho(1.0, level) if rho(1.0, level) < MAP - 60 else rho(0.1, level)
        cv.line(30, MAP - 30, 30 + L, MAP - 30, (210, 210, 230, 255), width=2)
    cv.save(path)


def render_overlay(path, size, level, pan, d, planets):
    """Time-dependent layer: night sector beyond the Earth and lines of sight.
    planets: list of (name, x, y, visible) in map coordinates."""
    cv = Canvas(size)
    elon, er = A.heliocentric("Earth", d)
    ex, ey = xy(elon, er, level, pan)
    sx, sy = HALF + pan[0], HALF + pan[1]
    cv.half_plane(ex, ey, ex - sx, ey - sy, (40, 60, 110, 60))
    for name, x, y, vis in planets:
        if name == "Earth":
            continue
        col = (90, 230, 120, 230) if vis else (150, 70, 70, 170)
        cv.line(ex, ey, x, y, col, dash=0 if vis else 4)
    cv.save(path)
