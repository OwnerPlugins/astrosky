# -*- coding: utf-8 -*-
"""AstroSky - eclipses.py: solar and lunar eclipses with local circumstances (approximate)."""
from __future__ import division

import math

from . import astro_calc as A

RE_KM = 6378.14
AU_KM = 149597870.7


def _topo(body, ts, lat, lon):
    """Topocentric RA/Dec (deg) and distance (km) of Sun or Moon."""
    d = A.day_number(ts)
    elon, elat, dist = A.geo_ecliptic(body, d)
    ra, dec = A.ecl_to_equ(elon, elat, d)
    dist_km = dist * (RE_KM if body == "Moon" else AU_KM)
    x = dist_km * A.cosd(dec) * A.cosd(ra)
    y = dist_km * A.cosd(dec) * A.sind(ra)
    z = dist_km * A.sind(dec)
    lst = A.lst(d, lon)
    gl = lat - 0.1924 * A.sind(2 * lat)          # geocentric latitude
    rho = 0.99833 + 0.00167 * A.cosd(2 * lat)
    x -= rho * RE_KM * A.cosd(gl) * A.cosd(lst)
    y -= rho * RE_KM * A.cosd(gl) * A.sind(lst)
    z -= rho * RE_KM * A.sind(gl)
    r = math.sqrt(x * x + y * y + z * z)
    return A.rev(A.atan2d(y, x)), A.asind(z / r), r


def _overlap(s, rs, rm):
    """Fraction of the solar disc covered by the Moon."""
    if s >= rs + rm:
        return 0.0
    if s <= abs(rm - rs):
        return 1.0 if rm >= rs else (rm * rm) / (rs * rs)
    a1 = rs * rs * math.acos((s * s + rs * rs - rm * rm) / (2 * s * rs))
    a2 = rm * rm * math.acos((s * s + rm * rm - rs * rs) / (2 * s * rm))
    a3 = 0.5 * math.sqrt(max(0.0, (-s + rs + rm) * (s + rs - rm) * (s - rs + rm) * (s + rs + rm)))
    return (a1 + a2 - a3) / (math.pi * rs * rs)


def _solar_state(t, lat, lon):
    sra, sdec, sd = _topo("Sun", t, lat, lon)
    mra, mdec, md = _topo("Moon", t, lat, lon)
    s = A.separation(sra, sdec, mra, mdec)
    rs = math.degrees(math.asin(696000.0 / sd))
    rm = math.degrees(math.asin(1737.4 / md))
    return s, rs, rm


def solar_local(t_new, lat, lon):
    """Local circumstances of a solar eclipse around the new moon time."""
    hits = []
    t = t_new - 4 * 3600
    while t <= t_new + 4 * 3600:
        s, rs, rm = _solar_state(t, lat, lon)
        if s < rs + rm + 0.3 and A.altitude("Sun", t, lat, lon) > -2:
            hits.append(t)
        t += 600
    if not hits:
        return None
    best = None
    first = last = None
    t = hits[0] - 600
    while t <= hits[-1] + 600:
        s, rs, rm = _solar_state(t, lat, lon)
        sun_alt = A.altitude("Sun", t, lat, lon)
        if s < rs + rm and sun_alt > -0.8:
            if first is None:
                first = t
            last = t
            mag = (rs + rm - s) / (2 * rs)
            if best is None or mag > best["mag"]:
                kind = "partial"
                if s < abs(rm - rs):
                    kind = "total" if rm >= rs else "annular"
                best = {"t": t, "mag": mag, "obsc": _overlap(s, rs, rm), "sun_alt": sun_alt,
                        "sun_az": A.position("Sun", t, lat, lon)["az"], "kind": kind}
        t += 60
    if not best:
        return None
    best["start"], best["end"] = first, last
    return best


def _geo(body, ts):
    d = A.day_number(ts)
    lo, la, dist = A.geo_ecliptic(body, d)
    ra, dec = A.ecl_to_equ(lo, la, d)
    return ra, dec, dist


def lunar_type(t_full):
    """Classify with the real umbra/penumbra radii (Danjon's 1.02 enlargement)."""
    best = None
    t = t_full - 4 * 3600
    while t <= t_full + 4 * 3600:
        mra, mdec, md = _geo("Moon", t)
        sra, sdec, sd = _geo("Sun", t)
        s = A.separation(mra, mdec, (sra + 180.0) % 360.0, -sdec)
        if best is None or s < best[1]:
            best = (t, s, md, sd)
        t += 600
    t, s, md, sd = best
    pm = math.degrees(math.asin(1.0 / md))                 # Moon horizontal parallax
    ps = 8.794 / 3600.0 / sd
    ss = 0.2666 / sd                                      # Sun semi-diameter
    sm = 0.2725 * pm                                      # Moon semi-diameter
    umbra = 1.02 * (pm - ss + ps)
    pen = 1.02 * (pm + ss + ps)
    if s + sm < umbra:
        kind = "total"
    elif s - sm < umbra:
        kind = "partial"
    elif s - sm < pen:
        kind = "penumbral"
    else:
        kind = None
    return kind, t


def solar_type(t_new):
    best = None
    t = t_new - 4 * 3600
    while t <= t_new + 4 * 3600:
        mra, mdec, md = _geo("Moon", t)
        sra, sdec, sd = _geo("Sun", t)
        s = A.separation(mra, mdec, sra, sdec)
        if best is None or s < best[1]:
            best = (t, s, md, sd)
        t += 600
    t, s, md, sd = best
    pm = math.degrees(math.asin(1.0 / md))
    ps = 8.794 / 3600.0 / sd
    ss = 0.2666 / sd
    sm = 0.2725 * pm
    if s > pm - ps + ss + sm:
        return None, t
    if s < pm - ps:
        # central: compare the Moon seen from the closest point of the Earth with the Sun
        sm_near = math.degrees(math.asin(1737.4 / ((md - 1.0) * RE_KM)))
        return ("total" if sm_near > ss else "annular"), t
    return "partial", t


SYNODIC = 29.530588853
NEW_MOON_2000 = 947182440.0     # 2000-01-06 18:14 UT


def _syzygy(t, target):
    """Refine a mean new (0) or full (180) moon to the true one."""
    for _ in range(4):
        d = A.day_number(t)
        diff = (A.moon_ecliptic(d)[0] - A.geo_ecliptic("Sun", d)[0] - target + 540.0) % 360.0 - 180.0
        t -= diff / 12.19 * 86400.0
        if abs(diff) < 0.001:
            break
    return t


_FIND = {}


def find(t0, years=3):
    """Eclipses from t0 for the given number of years (global list, cached)."""
    key = (int(t0 // 86400), years)
    if key in _FIND:
        return [dict(e) for e in _FIND[key]]
    t1 = t0 + years * 365.25 * 86400
    k = int((t0 - NEW_MOON_2000) / (SYNODIC * 86400.0)) - 1
    out = []
    while True:
        for half, target in ((0.0, 0.0), (0.5, 180.0)):
            tm = NEW_MOON_2000 + (k + half) * SYNODIC * 86400.0
            if tm > t1 + 2 * 86400:
                _FIND[key] = out
                return [dict(e) for e in out]
            if tm < t0 - 2 * 86400:
                continue
            te = _syzygy(tm, target)
            if not t0 <= te <= t1:
                continue
            if abs(A.moon_ecliptic(A.day_number(te))[1]) > 1.6:
                continue  # Moon too far from the node: no eclipse
            solar = target == 0.0
            kind, tmax = (solar_type if solar else lunar_type)(te)
            if kind is None:
                continue
            out.append({"time": tmax, "solar": solar, "kind": "Solar eclipse" if solar else "Lunar eclipse",
                        "sub": kind})
        k += 1


def local(e, lat, lon):
    """Add the local circumstances to an eclipse dict."""
    if e["solar"]:
        e["local"] = solar_local(e["time"], lat, lon)
    else:
        alt = A.position("Moon", e["time"], lat, lon)["alt"]
        e["moon_alt"] = alt
        e["local"] = {"visible": alt > 0, "moon_alt": alt}
    return e


# ------------------------------------------------------------ lunar occultations
OCC_STARS = (("Aldebaran", 4.599, 16.509), ("Regulus", 10.140, 11.967), ("Spica", 13.420, -11.161),
             ("Antares", 16.490, -26.432), ("Pleiades (M45)", 3.791, 24.117), ("Elnath", 5.438, 28.608))


def occultations(t0, t1, lat, lon):
    """The Moon passing in front of bright stars and planets, as seen from the observer."""
    out = []
    step = 3 * 3600
    targets = [(n, lambda t, ra=ra * 15.0, de=de: (ra, de)) for n, ra, de in OCC_STARS]
    for b in ("Venus", "Mars", "Jupiter", "Saturn", "Mercury", "Uranus", "Neptune"):
        targets.append((b, lambda t, b=b: _geo(b, t)[:2]))
    t = t0
    grid = []
    while t <= t1:
        grid.append((t,) + _geo("Moon", t)[:2])
        t += step
    for name, pos in targets:
        for k in range(len(grid)):
            tm, mra, mdec = grid[k]
            ra, de = pos(tm)
            if A.separation(mra, mdec, ra, de) > 2.2:
                continue
            # fine topocentric scan around this time
            first = last = None
            best = None
            tt = tm - step
            while tt <= tm + step:
                mra2, mdec2, md = _topo("Moon", tt, lat, lon)
                ra2, de2 = pos(tt)
                s = A.separation(mra2, mdec2, ra2, de2)
                rm = math.degrees(math.asin(1737.4 / md))
                if s < rm:
                    if first is None:
                        first = tt
                    last = tt
                if best is None or s < best[1]:
                    best = (tt, s)
                tt += 120
            if first and not any(o["name"] == name and abs(o["start"] - first) < 6 * 3600 for o in out):
                malt = A.position("Moon", first, lat, lon)["alt"]
                salt = A.altitude("Sun", first, lat, lon)
                out.append({"name": name, "start": first, "end": last, "moon_alt": malt, "sun_alt": salt,
                            "visible": malt > 3 and salt < -6 if name not in ("Venus", "Jupiter") else malt > 3})
    out.sort(key=lambda o: o["start"])
    return out
