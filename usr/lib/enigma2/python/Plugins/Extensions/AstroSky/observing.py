# -*- coding: utf-8 -*-
"""
AstroSky - observing.py
Light pollution (Bortle), telescope/eyepiece calculations and the plan of the evening.
"""
from __future__ import division

import math
import time

from . import astro_calc as A

# ------------------------------------------------------------ light pollution
BORTLE_NAMES = {1: "Excellent dark site", 2: "Truly dark site", 3: "Rural sky", 4: "Rural/suburban transition",
                5: "Suburban sky", 6: "Bright suburban sky", 7: "Suburban/urban transition", 8: "City sky",
                9: "Inner-city sky"}
BORTLE_NELM = {1: 7.6, 2: 7.1, 3: 6.6, 4: 6.1, 5: 5.6, 6: 5.1, 7: 4.6, 8: 4.1, 9: 4.0}


def sqm_from_artificial(art_mcd):
    """Sky quality (mag/arcsec²) from the artificial brightness of the 2015 World Atlas (mcd/m²)."""
    total = 0.171168465 + max(0.0, art_mcd)
    return math.log10(total / 108000000.0) / -0.4


def bortle_from_sqm(sqm):
    for lim, b in ((21.99, 1), (21.89, 2), (21.69, 3), (20.49, 4), (19.50, 5), (18.94, 6), (18.38, 7), (17.80, 8)):
        if sqm >= lim:
            return b
    return 9


# ------------------------------------------------------------ instrument
def parse_eyepieces(txt):
    out = []
    for p in (txt or "").replace(";", ",").split(","):
        try:
            v = float(p.strip().replace("mm", ""))
            if 1 <= v <= 60:
                out.append(v)
        except ValueError:
            pass
    return sorted(out, reverse=True)


def telescope(aperture, focal, eyepieces, afov):
    D, F = float(aperture), float(focal)
    res = {"D": D, "F": F, "fratio": F / D, "max_mag": 2.0 * D, "min_mag": D / 7.0,
           "dawes": 116.0 / D, "lim_mag": 2.7 + 5.0 * math.log10(D), "light": (D / 7.0) ** 2, "eps": []}
    for ep in eyepieces:
        mag = F / ep
        res["eps"].append({"fl": ep, "mag": mag, "fov": afov / mag, "pupil": D / mag})
    return res


def limiting_magnitude(instrument, bortle, aperture=0):
    """Faintest extended object worth looking for, by instrument and sky."""
    nelm = BORTLE_NELM.get(bortle, 5.6)
    if instrument == "eye":
        return nelm - 1.0
    if instrument == "binoculars":
        return nelm + 2.5
    tel = 2.7 + 5.0 * math.log10(max(aperture, 50)) if aperture else 12.0
    return tel - (bortle - 3) * 0.45 - 2.0   # extended objects lose more than stars


# ------------------------------------------------------------ evening plan
def plan(lat, lon, sky, dsos, passes, events, instrument="binoculars", bortle=5, aperture=0,
         start=None, end=None, slot=30):
    """List of (time, kind, title, where, note) ordered by time."""
    n = sky["night"]
    t0 = start or (n.get("sunset") or time.time()) + 1800
    t1 = end or n.get("dawn") or (t0 + 6 * 3600)
    lim = limiting_magnitude(instrument, bortle, aperture)
    cands = []
    for b in sky["bodies"]:
        if b["visible"]:
            cands.append({"kind": "planet", "key": b["body"], "title": b["body"], "mag": b["mag"],
                          "pos": (lambda t, bb=b["body"]: _altaz_body(bb, t, lat, lon)), "prio": 3 if b["body"] != "Moon" else 4})
    for o in dsos:
        if o["mag"] <= lim:
            cands.append({"kind": "dso", "key": "M%d" % o["m"], "title": o, "mag": o["mag"],
                          "pos": (lambda t, oo=o: A.alt_az(oo["ra"] * 15.0, oo["dec"], A.day_number(t), lat, lon)),
                          "prio": 2 if o["name"] else 1})
    out = []
    used = set()
    # fixed-time items: satellites and events of the night
    for p in passes:
        if p.visible and t0 - 1800 <= p.vis_from[0] <= t1:
            out.append((p.vis_from[0], "sat", p, None, None))
    for e in events:
        if t0 - 3 * 3600 <= e["time"] <= t1 and e["type"] in ("meteor", "conj", "eclipse", "opp"):
            out.append((max(e["time"], t0), "event", e, None, None))
    t = t0
    while t < t1 and len(used) < len(cands):
        best, score_best = None, -1
        for c in cands:
            if c["key"] in used:
                continue
            alt, az = c["pos"](t + slot * 30)
            if alt < 20:
                continue
            # prefer objects high now and about to set before the others, then the brightest
            later_alt, _a = c["pos"](t + 3 * 3600)
            score = alt + (10 - c["mag"]) * 2 + c["prio"] * 8 + (15 if later_alt < 20 else 0)
            if score > score_best:
                best, score_best = (c, alt, az), score
        if best:
            c, alt, az = best
            used.add(c["key"])
            out.append((t, c["kind"], c["title"], (alt, az), c))
        t += slot * 60
    out.sort(key=lambda x: x[0])
    return out


def _altaz_body(b, t, lat, lon):
    p = A.position(b, t, lat, lon)
    return p["alt"], p["az"]
