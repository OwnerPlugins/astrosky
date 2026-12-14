#!/usr/bin/python
# -*- coding: utf-8 -*-
"""
AstroSky - events.py
Upcoming sky events computed locally: moon phases, conjunctions,
oppositions, greatest elongations, equinoxes/solstices, possible eclipses
and the main meteor showers (IMO calendar).
"""
from __future__ import division

import time
import calendar

from . import astro_calc as A

# name, active from (m, d), peak (m, d), active to (m, d), ZHR, parent body
METEOR_SHOWERS = (
    ("Quadrantids", (12, 28), (1, 3), (1, 12), 110, "2003 EH1"),
    ("Lyrids", (4, 14), (4, 22), (4, 30), 18, "C/1861 G1 Thatcher"),
    ("Eta Aquariids", (4, 19), (5, 6), (5, 28), 50, "1P/Halley"),
    ("Southern Delta Aquariids", (7, 12), (7, 31), (8, 23), 25, "96P/Machholz"),
    ("Perseids", (7, 17), (8, 12), (8, 24), 100, "109P/Swift-Tuttle"),
    ("Draconids", (10, 6), (10, 8), (10, 10), 10, "21P/Giacobini-Zinner"),
    ("Orionids", (10, 2), (10, 21), (11, 7), 20, "1P/Halley"),
    ("Southern Taurids", (9, 10), (10, 10), (11, 20), 5, "2P/Encke"),
    ("Northern Taurids", (10, 20), (11, 12), (12, 10), 5, "2P/Encke"),
    ("Leonids", (11, 6), (11, 17), (11, 30), 15, "55P/Tempel-Tuttle"),
    ("Geminids", (12, 4), (12, 14), (12, 20), 150, "3200 Phaethon"),
    ("Ursids", (12, 17), (12, 22), (12, 26), 10, "8P/Tuttle"),
    # minor showers
    ("Gamma Normids", (2, 25), (3, 14), (3, 28), 6, "-"),
    ("Eta Lyrids", (5, 3), (5, 10), (5, 14), 3, "C/1983 H1 IRAS-Araki-Alcock"),
    ("June Bootids", (6, 22), (6, 27), (7, 2), 2, "7P/Pons-Winnecke"),
    ("Alpha Capricornids", (7, 3), (7, 30), (8, 15), 5, "169P/NEAT"),
    ("Kappa Cygnids", (8, 3), (8, 17), (8, 25), 3, "-"),
    ("Alpha Aurigids", (8, 28), (9, 1), (9, 5), 6, "C/1911 N1 Kiess"),
    ("September Epsilon Perseids", (9, 5), (9, 9), (9, 21), 5, "-"),
    ("October Camelopardalids", (10, 5), (10, 6), (10, 6), 5, "-"),
    ("Alpha Monocerotids", (11, 15), (11, 21), (11, 25), 5, "-"),
    ("Puppid-Velids", (12, 1), (12, 7), (12, 15), 10, "-"),
    ("Monocerotids", (11, 27), (12, 9), (12, 20), 3, "C/1917 F1 Mellish"),
    ("Sigma Hydrids", (12, 3), (12, 12), (12, 20), 7, "-"),
    ("Coma Berenicids", (12, 12), (12, 16), (12, 23), 3, "-"),
)

# Moon/planet close approaches with bright stars and deep-sky objects
# name, RA (h), Dec (deg), limit for the Moon (deg)
TARGETS = (
    ("Aldebaran", 4.599, 16.509, 6.0), ("Regulus", 10.140, 11.967, 6.0),
    ("Spica", 13.420, -11.161, 6.0), ("Antares", 16.490, -26.432, 6.0),
    ("Pollux", 7.755, 28.026, 6.0), ("Elnath", 5.438, 28.608, 4.0),
    ("Pleiades (M45)", 3.791, 24.117, 5.0), ("Beehive Cluster (M44)", 8.670, 19.670, 5.0),
    ("M35", 6.150, 24.333, 4.0), ("Lagoon Nebula (M8)", 18.063, -24.383, 4.0),
)

ICONS = {
    "moon": "☽", "conj": "☌", "opp": "☍", "elong": "↗",
    "season": "☀", "eclipse": "◑", "meteor": "☄",
}


def _ev(t, typ, fmt, args=(), tfmt="", targs=()):
    """Event dict; fmt/args kept so the GUI can translate them."""
    return {"time": t, "type": typ, "title": fmt % tuple(args), "text": tfmt % tuple(targs) if tfmt else "",
            "fmt": fmt, "args": tuple(args), "tfmt": tfmt, "targs": tuple(targs)}


def _bisect(f, t0, t1, iters=30):
    f0 = f(t0)
    for _ in range(iters):
        tm = (t0 + t1) / 2.0
        fm = f(tm)
        if (fm < 0) == (f0 < 0):
            t0, f0 = tm, fm
        else:
            t1 = tm
    return (t0 + t1) / 2.0


def _wrap(x):
    """Angle to -180..180."""
    return (x + 180.0) % 360.0 - 180.0


def moon_phases(t0, t1):
    out = []
    names = {0: "New Moon", 90: "First Quarter", 180: "Full Moon", 270: "Last Quarter"}
    step = 6 * 3600
    for target, name in names.items():
        def f(t, target=target):
            return _wrap(A.moon_phase(A.day_number(t))["age_deg"] - target)
        t, prev = t0, f(t0)
        while t < t1:
            t2 = t + step
            cur = f(t2)
            if prev < 0 <= cur and abs(cur - prev) < 90:
                te = _bisect(f, t, t2)
                ev = _ev(te, "moon", "%s", (name,))
                d = A.day_number(te)
                if target in (0, 180):
                    _, mlat, _ = A.moon_ecliptic(d)
                    lim = 1.55 if target == 0 else 1.45
                    if abs(mlat) < lim:
                        kind = "Solar eclipse" if target == 0 else "Lunar eclipse"
                        out.append(_ev(te, "eclipse", "%s (somewhere on Earth)", (kind,),
                                       "Moon latitude %.2f deg at syzygy", (mlat,)))
                out.append(ev)
            t, prev = t2, cur
    return out


def seasons(t0, t1):
    out = []
    names = {0: "March equinox", 90: "June solstice",
             180: "September equinox", 270: "December solstice"}
    for target, name in names.items():
        def f(t, target=target):
            return _wrap(A.geo_ecliptic("Sun", A.day_number(t))[0] - target)
        t, prev = t0, f(t0)
        while t < t1:
            t2 = t + 86400
            cur = f(t2)
            if prev < 0 <= cur and abs(cur - prev) < 90:
                out.append(_ev(_bisect(f, t, t2), "season", "%s", (name,)))
            t, prev = t2, cur
    return out


def oppositions_elongations(t0, t1):
    out = []
    step = 86400
    for body in ("Mars", "Jupiter", "Saturn", "Uranus", "Neptune"):
        def f(t, body=body):
            d = A.day_number(t)
            return _wrap(A.geo_ecliptic(body, d)[0] - A.geo_ecliptic("Sun", d)[0] - 180.0)
        t, prev = t0, f(t0)
        while t < t1:
            t2 = t + step
            cur = f(t2)
            if (prev < 0) != (cur < 0) and abs(cur - prev) < 90:
                te = _bisect(f, t, t2)
                out.append(_ev(te, "opp", "%s at opposition", (body,),
                               "Mag %.1f - best of the year", (A.magnitude(body, A.day_number(te)),)))
            t, prev = t2, cur
    for body in ("Mercury", "Venus"):
        vals = []
        t = t0 - step
        while t < t1 + step:
            vals.append((t, A.elongation(body, A.day_number(t))))
            t += step
        for i in range(1, len(vals) - 1):
            a, b, c = abs(vals[i - 1][1]), abs(vals[i][1]), abs(vals[i + 1][1])
            if b > a and b >= c and b > 15 and t0 <= vals[i][0] <= t1:
                side = "evening (E)" if vals[i][1] > 0 else "morning (W)"
                out.append(_ev(vals[i][0], "elong", "%s greatest elongation", (body,),
                               "%.1f deg, %s sky", (b, side)))
    return out


def conjunctions(t0, t1, lat, lon):
    """Close approaches: Moon-planet < 4 deg, planet-planet < 3 deg."""
    bodies = ("Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune")
    step = 3 * 3600
    times = []
    t = t0
    while t <= t1:
        times.append(t)
        t += step
    pos = {}
    for b in bodies:
        arr = []
        for t in times:
            d = A.day_number(t)
            lo, la, _ = A.geo_ecliptic(b, d)
            arr.append(A.ecl_to_equ(lo, la, d))
        pos[b] = arr
    out = []
    for i, b1 in enumerate(bodies):
        for b2 in bodies[i + 1:]:
            lim = 6.5 if b1 == "Moon" else 3.0
            seps = [A.separation(p1[0], p1[1], p2[0], p2[1])
                    for p1, p2 in zip(pos[b1], pos[b2])]
            for k in range(1, len(seps) - 1):
                if seps[k] < lim and seps[k] <= seps[k - 1] and seps[k] < seps[k + 1]:
                    te = times[k]
                    d = A.day_number(te)
                    elo = abs(A.elongation(b2, d))
                    if elo < 10:
                        continue  # too close to the Sun to see
                    out.append(_ev(te, "conj", "%s - %s conjunction", (b1, b2),
                                   "Separation %.1f deg", (seps[k],)))
    return out


def meteor_events(t0, t1):
    out = []
    y0 = time.gmtime(t0).tm_year
    for year in (y0, y0 + 1):
        for name, start, peak, end, zhr, parent in METEOR_SHOWERS:
            tp = calendar.timegm((year, peak[0], peak[1], 0, 0, 0))
            if t0 - 86400 <= tp <= t1:
                ill = A.moon_phase(A.day_number(tp))["illum"] * 100
                q = "excellent" if ill < 25 else ("fair" if ill < 60 else "poor (moonlight)")
                e = _ev(tp, "meteor", "%s peak", (name,),
                        "ZHR %d, Moon %d%%, conditions %s. Parent: %s. Active %02d/%02d - %02d/%02d",
                        (zhr, ill, q, parent, start[1], start[0], end[1], end[0]))
                e.update({"zhr": zhr, "moon": ill})
                out.append(e)
    return out


def _scan_extrema(f, t0, t1, step):
    """Return (time, value, kind) for local minima/maxima of f."""
    ts = []
    t = t0 - step
    while t <= t1 + step:
        ts.append((t, f(t)))
        t += step
    out = []
    for i in range(1, len(ts) - 1):
        a, b, c = ts[i - 1][1], ts[i][1], ts[i + 1][1]
        if (b < a and b <= c) or (b > a and b >= c):
            lo, hi = ts[i - 1][0], ts[i + 1][0]
            mn = b < a
            for _ in range(25):  # golden-ish ternary refinement
                m1, m2 = lo + (hi - lo) / 3.0, hi - (hi - lo) / 3.0
                f1, f2 = f(m1), f(m2)
                if (f1 < f2) == mn:
                    hi = m2
                else:
                    lo = m1
            tm = (lo + hi) / 2.0
            if t0 <= tm <= t1:
                out.append((tm, f(tm), "min" if mn else "max"))
    return out


def apsides(t0, t1):
    out = []
    for tm, dist, kind in _scan_extrema(lambda t: A.moon_ecliptic(A.day_number(t))[2], t0, t1, 6 * 3600):
        km = dist * 6378.14
        if kind == "min":
            out.append(_ev(tm, "apsis", "Moon at perigee", (), "%d km from Earth", (km,)))
        else:
            out.append(_ev(tm, "apsis", "Moon at apogee", (), "%d km from Earth", (km,)))
    return out


def quadratures(t0, t1):
    out = []
    for body in ("Mars", "Jupiter", "Saturn", "Uranus", "Neptune"):
        for target, side in ((90.0, "east (evening)"), (-90.0, "west (morning)")):
            def f(t, body=body, target=target):
                d = A.day_number(t)
                return _wrap(A.geo_ecliptic(body, d)[0] - A.geo_ecliptic("Sun", d)[0] - target)
            t, prev = t0, f(t0)
            while t < t1:
                t2 = t + 86400
                cur = f(t2)
                if (prev < 0) != (cur < 0) and abs(cur - prev) < 90:
                    out.append(_ev(_bisect(f, t, t2), "quad", "%s at quadrature", (body,),
                                   "90 deg %s of the Sun", (side,)))
                t, prev = t2, cur
    return out


def star_conjunctions(t0, t1):
    """Moon/planets close to bright stars and Messier objects.
    Positions are computed once on a time grid and shared by all targets."""
    out = []
    for body in ("Moon", "Venus", "Mars", "Jupiter", "Saturn"):
        step = 3 * 3600 if body == "Moon" else 86400
        grid = []
        t = t0 - step
        while t <= t1 + step:
            d = A.day_number(t)
            lo, la, _ = A.geo_ecliptic(body, d)
            grid.append((t,) + A.ecl_to_equ(lo, la, d))
            t += step

        def pos(t, body=body):
            d = A.day_number(t)
            lo, la, _ = A.geo_ecliptic(body, d)
            return A.ecl_to_equ(lo, la, d)
        for name, ra_h, dec, lim in TARGETS:
            if body != "Moon":
                lim = 2.0
            ra = ra_h * 15.0
            seps = [A.separation(r, de, ra, dec) for (_t, r, de) in grid]
            for k in range(1, len(seps) - 1):
                if seps[k] < lim + 1.0 and seps[k] <= seps[k - 1] and seps[k] < seps[k + 1]:
                    lo_t, hi_t = grid[k - 1][0], grid[k + 1][0]
                    for _i in range(18):
                        m1, m2 = lo_t + (hi_t - lo_t) / 3.0, hi_t - (hi_t - lo_t) / 3.0
                        p1, p2 = pos(m1), pos(m2)
                        if A.separation(p1[0], p1[1], ra, dec) < A.separation(p2[0], p2[1], ra, dec):
                            hi_t = m2
                        else:
                            lo_t = m1
                    tm = (lo_t + hi_t) / 2.0
                    pm = pos(tm)
                    sep = A.separation(pm[0], pm[1], ra, dec)
                    if t0 <= tm <= t1 and sep < lim and abs(A.elongation(body, A.day_number(tm))) > 15:
                        out.append(_ev(tm, "conj", "%s - %s conjunction", (body, name),
                                       "Separation %.1f deg", (sep,)))
    return out


def month_range(year, month):
    t0 = time.mktime((year, month, 1, 0, 0, 0, 0, 0, -1))
    ny, nm = (year + 1, 1) if month == 12 else (year, month + 1)
    return t0, time.mktime((ny, nm, 1, 0, 0, 0, 0, 0, -1))


def active_showers(ts):
    """Meteor showers active on the given date."""
    lt = time.gmtime(ts)
    md = (lt.tm_mon, lt.tm_mday)
    act = []
    for name, start, peak, end, zhr, parent in METEOR_SHOWERS:
        if start <= end:
            on = start <= md <= end
        else:
            on = md >= start or md <= end
        if on:
            act.append((name, peak, zhr))
    return act


_CACHE = {}


def upcoming(lat, lon, days=60, ts=None, t_end=None):
    """Events between ts and t_end (or ts + days). Results are cached per hour and place."""
    t0 = ts or time.time()
    t1 = t_end or (t0 + days * 86400)
    key = (int(t0 // 3600), int(t1 // 3600), round(lat, 2), round(lon, 2))
    if key in _CACHE:
        return list(_CACHE[key])
    if len(_CACHE) > 40:
        _CACHE.clear()
    res = _upcoming(lat, lon, t0, t1)
    _CACHE[key] = res
    return list(res)


def _upcoming(lat, lon, t0, t1):
    evs = []
    for fn in (moon_phases, seasons, oppositions_elongations, meteor_events,
               apsides, quadratures, star_conjunctions):
        time.sleep(0)
        try:
            evs.extend(fn(t0, t1))
        except Exception as e:
            print("[AstroSky] events error", fn.__name__, e)
    try:
        evs.extend(conjunctions(t0, t1, lat, lon))
    except Exception as e:
        print("[AstroSky] conj error", e)
    try:
        from . import eclipses as X
        for o in X.occultations(t0, t1, lat, lon):
            e = _ev(o["start"], "occ", "Moon occults %s", (o["name"],),
                    "From %s to %s, Moon %d° high%s", (time.strftime("%H:%M", time.localtime(o["start"])),
                                                         time.strftime("%H:%M", time.localtime(o["end"])),
                                                         o["moon_alt"], "" if o["visible"] else " (not visible)"))
            e["visible"] = o["visible"]
            evs.append(e)
    except Exception as e:
        print("[AstroSky] occultation error", e)
    evs.sort(key=lambda e: e["time"])
    return evs


def best_visibility(e, lat, lon):
    """For a conjunction: the moment around the event when the pair is
    highest in a dark sky (Sun below -10 deg). Returns (ts, alt, az) or None."""
    if e.get("type") != "conj":
        return None
    body = e["args"][1] if e["args"][0] == "Moon" and e["args"][1] in A.BODIES else e["args"][0]
    best = None
    t = e["time"] - 14 * 3600
    while t <= e["time"] + 14 * 3600:
        if A.altitude("Sun", t, lat, lon) < -10:
            p = A.position(body, t, lat, lon)
            if p["alt"] > 5 and (best is None or p["alt"] > best[1]):
                best = (t, p["alt"], p["az"])
        t += 900
    return best


def day_info(lat, lon, day_ts):
    """Sun and Moon rise/set for the local day starting at day_ts (00:00)."""
    out = {}
    for b in ("Sun", "Moon"):
        rises, sets, tt, alt = A._crossings(b, day_ts, day_ts + 86400, lat, lon, A.H0[b])
        out[b] = (rises[0] if rises else None, sets[0] if sets else None, tt)
    ph = A.moon_phase(A.day_number(day_ts + 43200))
    out["phase"] = ph
    out["phase_name"] = A.moon_phase_name(ph["age_deg"])
    return out
