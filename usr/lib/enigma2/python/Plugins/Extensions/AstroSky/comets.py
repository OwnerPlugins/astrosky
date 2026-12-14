# -*- coding: utf-8 -*-
"""
AstroSky - comets.py
Bright comets from the Minor Planet Center orbital elements (Soft00Cmt.txt):
positions for elliptic, near-parabolic and hyperbolic orbits, magnitude and visibility.
"""
from __future__ import division

import calendar
import math
import time

from . import astro_calc as A

GAUSS_K = 0.01720209895


def parse(text):
    """MPC one-line comet elements (fixed columns)."""
    out = []
    for line in text.splitlines():
        if len(line) < 102:
            continue
        try:
            y, m = int(line[14:18]), int(line[19:21])
            day = float(line[22:29])
            tp = calendar.timegm((y, m, 1, 0, 0, 0)) + (day - 1.0) * 86400.0
            q = float(line[30:39])
            e = float(line[41:49])
            w = float(line[51:59])
            node = float(line[61:69])
            inc = float(line[71:79])
            H = float(line[91:95]) if line[91:95].strip() else 99.0
            G = float(line[96:100]) if line[96:100].strip() else 4.0
            name = line[102:158].strip()
        except ValueError:
            continue
        out.append({"name": name, "tp": tp, "q": q, "e": e, "w": w, "N": node, "i": inc, "H": H, "G": G})
    return out


def helio(c, ts):
    """Heliocentric ecliptic xyz (AU) at unix time ts."""
    q, e = c["q"], c["e"]
    dt = (ts - c["tp"]) / 86400.0
    if e < 0.98:
        a = q / (1.0 - e)
        n = GAUSS_K / (a ** 1.5)
        M = math.degrees(n * dt)
        E = math.radians(A._kepler(M, e))
        xv = a * (math.cos(E) - e)
        yv = a * math.sqrt(1 - e * e) * math.sin(E)
    elif e <= 1.02:
        # near-parabolic: Barker's equation
        W = 3.0 * GAUSS_K / math.sqrt(2.0 * q ** 3) * dt
        Y = math.pow(W / 2.0 + math.sqrt(W * W / 4.0 + 1.0), 1.0 / 3.0)
        s = Y - 1.0 / Y
        v = 2.0 * math.atan(s)
        r = q * (1.0 + s * s)
        xv, yv = r * math.cos(v), r * math.sin(v)
    else:
        a = q / (e - 1.0)
        M = GAUSS_K / (a ** 1.5) * dt
        H = math.asinh(M / e) if abs(M) < 1e6 else math.copysign(math.log(2 * abs(M) / e), M)
        for _ in range(50):
            dH = (e * math.sinh(H) - H - M) / (e * math.cosh(H) - 1.0)
            H -= dH
            if abs(dH) < 1e-10:
                break
        xv = a * (e - math.cosh(H))
        yv = a * math.sqrt(e * e - 1.0) * math.sinh(H)
    v = math.atan2(yv, xv)
    r = math.hypot(xv, yv)
    N, i, w = math.radians(c["N"]), math.radians(c["i"]), math.radians(c["w"])
    vw = v + w
    x = r * (math.cos(N) * math.cos(vw) - math.sin(N) * math.sin(vw) * math.cos(i))
    y = r * (math.sin(N) * math.cos(vw) + math.cos(N) * math.sin(vw) * math.cos(i))
    z = r * math.sin(vw) * math.sin(i)
    return x, y, z, r


def state(c, ts):
    x, y, z, r = helio(c, ts)
    d = A.day_number(ts)
    slon, sr, xs, ys = A.sun_ecliptic(d)
    gx, gy, gz = x + xs, y + ys, z
    delta = math.sqrt(gx * gx + gy * gy + gz * gz)
    lon = A.rev(A.atan2d(gy, gx))
    lat = A.atan2d(gz, math.hypot(gx, gy))
    ra, dec = A.ecl_to_equ(lon, lat, d)
    mag = c["H"] + 5.0 * math.log10(max(delta, 1e-4)) + 2.5 * c["G"] * math.log10(max(r, 1e-4))
    elong = A.rev(lon - slon)
    return {"r": r, "delta": delta, "ra": ra, "dec": dec, "mag": mag,
            "elong": elong if elong < 180 else elong - 360, "hlon": A.rev(A.atan2d(y, x))}


def bright(comets, ts=None, limit=12.0, n=25):
    ts = ts or time.time()
    out = []
    for k, c in enumerate(comets):
        if k % 50 == 0:
            time.sleep(0)
        if c["H"] > 20:
            continue
        try:
            s = state(c, ts)
        except (ValueError, OverflowError, ZeroDivisionError):
            continue
        if s["mag"] <= limit:
            s.update(c)
            out.append(s)
    out.sort(key=lambda s: s["mag"])
    return out[:n]


def tonight(c, lat, lon, night):
    """Best altitude/time/direction of a comet in tonight's dark hours."""
    t0 = night.get("nautical_dusk") or night.get("sunset")
    t1 = night.get("nautical_dawn") or night.get("sunrise")
    best = None
    if not t0 or not t1:
        return None
    t = t0
    while t <= t1:
        s = state(c, t)
        alt, az = A.alt_az(s["ra"], s["dec"], A.day_number(t), lat, lon)
        if best is None or alt > best[1]:
            best = (t, alt, az)
        t += 1800
    return best
