#!/usr/bin/python
# -*- coding: utf-8 -*-
"""
AstroSky - satellites.py
Visible passes of the ISS and other bright satellites (pure-Python SGP4).
"""
from __future__ import division

import math
import time

from . import astro_calc as A
from .sgp4lib.model import Satrec

SATS = ((25544, "ISS", -1.8), (48274, "Tiangong (CSS)", -0.8), (20580, "Hubble (HST)", 1.5))
RE = 6378.137
E2 = 0.00669437999014
AU_KM = 149597870.7


def _jd(ts):
    jd = ts / 86400.0 + 2440587.5
    return math.floor(jd), jd - math.floor(jd)


def _observer(lat, lon, h=0.0):
    p, l = math.radians(lat), math.radians(lon)
    N = RE / math.sqrt(1 - E2 * math.sin(p) ** 2)
    return ((N + h) * math.cos(p) * math.cos(l), (N + h) * math.cos(p) * math.sin(l),
            (N * (1 - E2) + h) * math.sin(p))


def _sun_eq(d):
    lon, r, _, _ = A.sun_ecliptic(d)
    ecl = math.radians(A.obliquity(d))
    x = math.cos(math.radians(lon))
    y = math.sin(math.radians(lon))
    return (x * r * AU_KM, y * math.cos(ecl) * r * AU_KM, y * math.sin(ecl) * r * AU_KM)


class Pass(object):
    pass


def look(sat, ts, lat, lon, obs=None):
    """alt, az (deg), range (km), sunlit (bool) of the satellite at ts."""
    jd, fr = _jd(ts)
    err, r, v = sat.sgp4(jd, fr)
    if err:
        return None
    d = A.day_number(ts)
    g = math.radians(A.lst(d, 0.0))
    cg, sg = math.cos(g), math.sin(g)
    x, y, z = r[0] * cg + r[1] * sg, -r[0] * sg + r[1] * cg, r[2]     # TEME -> ECEF
    ox, oy, oz = obs or _observer(lat, lon)
    rx, ry, rz = x - ox, y - oy, z - oz
    p, l = math.radians(lat), math.radians(lon)
    s = math.sin(p) * math.cos(l) * rx + math.sin(p) * math.sin(l) * ry - math.cos(p) * rz
    e = -math.sin(l) * rx + math.cos(l) * ry
    zz = math.cos(p) * math.cos(l) * rx + math.cos(p) * math.sin(l) * ry + math.sin(p) * rz
    rng = math.sqrt(rx * rx + ry * ry + rz * rz)
    alt = math.degrees(math.asin(zz / rng))
    az = math.degrees(math.atan2(e, -s)) % 360.0
    # Earth's shadow (cylinder) using the inertial position
    sx, sy, sz = _sun_eq(d)
    sn = math.sqrt(sx * sx + sy * sy + sz * sz)
    dot = (r[0] * sx + r[1] * sy + r[2] * sz) / sn
    perp = math.sqrt(max(0.0, r[0] ** 2 + r[1] ** 2 + r[2] ** 2 - dot * dot))
    sunlit = dot > 0 or perp > RE
    return alt, az, rng, sunlit


def subpoint(sat, ts):
    jd, fr = _jd(ts)
    err, r, v = sat.sgp4(jd, fr)
    if err:
        return None
    g = math.radians(A.lst(A.day_number(ts), 0.0))
    x, y = r[0] * math.cos(g) + r[1] * math.sin(g), -r[0] * math.sin(g) + r[1] * math.cos(g)
    lon = math.degrees(math.atan2(y, x))
    lat = math.degrees(math.atan2(r[2], math.hypot(x, y)))
    h = math.sqrt(r[0] ** 2 + r[1] ** 2 + r[2] ** 2) - RE
    return lat, lon, h


def passes(tle1, tle2, lat, lon, days=3, std_mag=-1.8, t0=None, min_alt=10.0):
    sat = Satrec.twoline2rv(tle1, tle2)
    obs = _observer(lat, lon)
    t0 = t0 or time.time()
    t1 = t0 + days * 86400
    out = []
    t = t0
    prev = look(sat, t, lat, lon, obs)
    step = 60.0
    n = 0
    while t < t1 and prev:
        n += 1
        if n % 40 == 0:
            time.sleep(0)  # let the GUI thread run
        t2 = t + step
        cur = look(sat, t2, lat, lon, obs)
        if not cur:
            break
        if prev[0] < 0 <= cur[0]:
            # refine rise
            lo, hi = t, t2
            for _ in range(8):
                m = (lo + hi) / 2
                if look(sat, m, lat, lon, obs)[0] < 0:
                    lo = m
                else:
                    hi = m
            rise = hi
            # follow the pass every 10 s
            tt, best, vis_from, vis_to, mag = rise, None, None, None, 99.0
            pts = []
            while True:
                lk = look(sat, tt, lat, lon, obs)
                if not lk or lk[0] < 0:
                    break
                pts.append((tt, lk[0], lk[1]))
                if best is None or lk[0] > best[1]:
                    best = (tt, lk[0], lk[1])
                sun_alt = A.altitude("Sun", tt, lat, lon)
                if lk[3] and sun_alt < -6 and lk[0] >= min_alt:
                    if vis_from is None:
                        vis_from = (tt, lk[0], lk[1])
                    vis_to = (tt, lk[0], lk[1])
                    mag = min(mag, std_mag + 5 * math.log10(lk[2] / 1000.0))
                tt += 10.0
            if best and best[1] >= min_alt:
                p = Pass()
                p.rise, p.rise_az = rise, pts[0][2]
                p.max_t, p.max_alt, p.max_az = best
                p.set, p.set_az = tt, pts[-1][2]
                p.visible = vis_from is not None
                p.vis_from, p.vis_to = vis_from, vis_to
                p.mag = mag if p.visible else None
                p.track = pts[::3]
                out.append(p)
            t = tt
            prev = look(sat, t, lat, lon, obs)
            continue
        t, prev = t2, cur
    return out
