#!/usr/bin/python
# -*- coding: utf-8 -*-
"""
AstroSky - astro_calc.py
Pure-Python ephemeris (no numpy) for Enigma2 receivers.
Sun, Moon and planets after Paul Schlyter's low-precision method
(about 1-2 arcmin), plus rise/transit/set, twilight and visibility.
"""
from __future__ import division

import calendar
import math
import time
from datetime import datetime, timedelta

RAD = math.pi / 180.0
DEG = 180.0 / math.pi

PLANETS = ("Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune")
BODIES = ("Sun", "Moon") + PLANETS


def rev(x):
    return x - math.floor(x / 360.0) * 360.0


def sind(x):
    return math.sin(x * RAD)


def cosd(x):
    return math.cos(x * RAD)


def atan2d(y, x):
    return math.atan2(y, x) * DEG


def asind(x):
    return math.asin(max(-1.0, min(1.0, x))) * DEG


def acosd(x):
    return math.acos(max(-1.0, min(1.0, x))) * DEG


def localtime(ts):
    """time.localtime() that also works after January 2038 on 32-bit boxes."""
    try:
        return time.localtime(ts)
    except (OverflowError, ValueError, OSError):
        return (datetime(1970, 1, 1) + timedelta(seconds=int(ts) - time.timezone)).timetuple()


def mktime(tup):
    """time.mktime() that also works after January 2038 on 32-bit boxes."""
    try:
        return time.mktime(tup)
    except (OverflowError, ValueError, OSError):
        return float(calendar.timegm(tup) + time.timezone)


def day_number(ts):
    """Days since 2000 Jan 0.0 UT (Schlyter epoch) from a unix timestamp."""
    return ts / 86400.0 + 2440587.5 - 2451543.5


def _elements(body, d):
    if body == "Sun":
        return (0.0, 0.0, 282.9404 + 4.70935e-5 * d, 1.0,
                0.016709 - 1.151e-9 * d, 356.0470 + 0.9856002585 * d)
    if body == "Moon":
        return (125.1228 - 0.0529538083 * d, 5.1454, 318.0634 + 0.1643573223 * d,
                60.2666, 0.054900, 115.3654 + 13.0649929509 * d)
    if body == "Mercury":
        return (48.3313 + 3.24587e-5 * d, 7.0047 + 5.00e-8 * d, 29.1241 + 1.01444e-5 * d,
                0.387098, 0.205635 + 5.59e-10 * d, 168.6562 + 4.0923344368 * d)
    if body == "Venus":
        return (76.6799 + 2.46590e-5 * d, 3.3946 + 2.75e-8 * d, 54.8910 + 1.38374e-5 * d,
                0.723330, 0.006773 - 1.302e-9 * d, 48.0052 + 1.6021302244 * d)
    if body == "Mars":
        return (49.5574 + 2.11081e-5 * d, 1.8497 - 1.78e-8 * d, 286.5016 + 2.92961e-5 * d,
                1.523688, 0.093405 + 2.516e-9 * d, 18.6021 + 0.5240207766 * d)
    if body == "Jupiter":
        return (100.4542 + 2.76854e-5 * d, 1.3030 - 1.557e-7 * d, 273.8777 + 1.64505e-5 * d,
                5.20256, 0.048498 + 4.469e-9 * d, 19.8950 + 0.0830853001 * d)
    if body == "Saturn":
        return (113.6634 + 2.38980e-5 * d, 2.4886 - 1.081e-7 * d, 339.3939 + 2.97661e-5 * d,
                9.55475, 0.055546 - 9.499e-9 * d, 316.9670 + 0.0334442282 * d)
    if body == "Uranus":
        return (74.0005 + 1.3978e-5 * d, 0.7733 + 1.9e-8 * d, 96.6612 + 3.0565e-5 * d,
                19.18171 - 1.55e-8 * d, 0.047318 + 7.45e-9 * d, 142.5905 + 0.011725806 * d)
    if body == "Neptune":
        return (131.7806 + 3.0173e-5 * d, 1.7700 - 2.55e-7 * d, 272.8461 - 6.027e-6 * d,
                30.05826 + 3.313e-8 * d, 0.008606 + 2.15e-9 * d, 260.2471 + 0.005995147 * d)
    raise ValueError(body)


def _kepler(M, e):
    M = rev(M)
    E = M + DEG * e * sind(M) * (1.0 + e * cosd(M))
    for _ in range(10):
        dE = (E - DEG * e * sind(E) - M) / (1.0 - e * cosd(E))
        E -= dE
        if abs(dE) < 1e-6:
            break
    return E


def _orbit_xyz(body, d):
    """Ecliptic rectangular coords (heliocentric; geocentric for Moon)."""
    N, i, w, a, e, M = _elements(body, d)
    E = _kepler(M, e)
    xv = a * (cosd(E) - e)
    yv = a * math.sqrt(1.0 - e * e) * sind(E)
    v = atan2d(yv, xv)
    r = math.sqrt(xv * xv + yv * yv)
    vw = v + w
    x = r * (cosd(N) * cosd(vw) - sind(N) * sind(vw) * cosd(i))
    y = r * (sind(N) * cosd(vw) + cosd(N) * sind(vw) * cosd(i))
    z = r * sind(vw) * sind(i)
    return x, y, z, r, M


def _perturb(body, d, lon, lat, r):
    Mj = rev(_elements("Jupiter", d)[5])
    Ms = rev(_elements("Saturn", d)[5])
    Mu = rev(_elements("Uranus", d)[5])
    if body == "Jupiter":
        lon += (-0.332 * sind(2 * Mj - 5 * Ms - 67.6) - 0.056 * sind(2 * Mj - 2 * Ms + 21)
                + 0.042 * sind(3 * Mj - 5 * Ms + 21) - 0.036 * sind(Mj - 2 * Ms)
                + 0.022 * cosd(Mj - Ms) + 0.023 * sind(2 * Mj - 3 * Ms + 52)
                - 0.016 * sind(Mj - 5 * Ms - 69))
    elif body == "Saturn":
        lon += (0.812 * sind(2 * Mj - 5 * Ms - 67.6) - 0.229 * cosd(2 * Mj - 4 * Ms - 2)
                + 0.119 * sind(Mj - 2 * Ms - 3) + 0.046 * sind(2 * Mj - 6 * Ms - 69)
                + 0.014 * sind(Mj - 3 * Ms + 32))
        lat += -0.020 * cosd(2 * Mj - 4 * Ms - 2) + 0.018 * sind(2 * Mj - 6 * Ms - 49)
    elif body == "Uranus":
        lon += (0.040 * sind(Ms - 2 * Mu + 6) + 0.035 * sind(Ms - 3 * Mu + 33)
                - 0.015 * sind(Mj - Mu + 20))
    return lon, lat, r


def obliquity(d):
    return 23.4393 - 3.563e-7 * d


def sun_ecliptic(d):
    """Geocentric ecliptic lon (deg), distance (AU), and rect x,y."""
    N, i, w, a, e, M = _elements("Sun", d)
    E = _kepler(M, e)
    xv = cosd(E) - e
    yv = math.sqrt(1.0 - e * e) * sind(E)
    v = atan2d(yv, xv)
    r = math.sqrt(xv * xv + yv * yv)
    lon = rev(v + w)
    return lon, r, r * cosd(lon), r * sind(lon)


def moon_ecliptic(d):
    """Geocentric ecliptic lon, lat (deg) and distance (Earth radii)."""
    x, y, z, r, Mm = _orbit_xyz("Moon", d)
    lon = atan2d(y, x)
    lat = atan2d(z, math.sqrt(x * x + y * y))
    Nm, _, wm, _, _, _ = _elements("Moon", d)
    Ms = rev(_elements("Sun", d)[5])
    ws = _elements("Sun", d)[2]
    Ls = Ms + ws
    Lm = Mm + wm + Nm
    D = Lm - Ls
    F = Lm - Nm
    lon += (-1.274 * sind(Mm - 2 * D) + 0.658 * sind(2 * D) - 0.186 * sind(Ms)
            - 0.059 * sind(2 * Mm - 2 * D) - 0.057 * sind(Mm - 2 * D + Ms)
            + 0.053 * sind(Mm + 2 * D) + 0.046 * sind(2 * D - Ms) + 0.041 * sind(Mm - Ms)
            - 0.035 * sind(D) - 0.031 * sind(Mm + Ms) - 0.015 * sind(2 * F - 2 * D)
            + 0.011 * sind(Mm - 4 * D))
    lat += (-0.173 * sind(F - 2 * D) - 0.055 * sind(Mm - F - 2 * D)
            - 0.046 * sind(Mm + F - 2 * D) + 0.033 * sind(F + 2 * D) + 0.017 * sind(2 * Mm + F))
    r += -0.58 * cosd(Mm - 2 * D) - 0.46 * cosd(2 * D)
    return rev(lon), lat, r


def geo_ecliptic(body, d):
    """Geocentric ecliptic lon, lat, distance (AU; Earth radii for Moon)."""
    if body == "Sun":
        lon, r, _, _ = sun_ecliptic(d)
        return lon, 0.0, r
    if body == "Moon":
        return moon_ecliptic(d)
    x, y, z, r, _ = _orbit_xyz(body, d)
    hlon = atan2d(y, x)
    hlat = atan2d(z, math.sqrt(x * x + y * y))
    hlon, hlat, r = _perturb(body, d, hlon, hlat, r)
    x = r * cosd(hlon) * cosd(hlat)
    y = r * sind(hlon) * cosd(hlat)
    z = r * sind(hlat)
    _, _, xs, ys = sun_ecliptic(d)
    xg, yg, zg = x + xs, y + ys, z
    dist = math.sqrt(xg * xg + yg * yg + zg * zg)
    return rev(atan2d(yg, xg)), atan2d(zg, math.sqrt(xg * xg + yg * yg)), dist


def ecl_to_equ(lon, lat, d):
    ecl = obliquity(d)
    x = cosd(lon) * cosd(lat)
    y = sind(lon) * cosd(lat)
    z = sind(lat)
    ye = y * cosd(ecl) - z * sind(ecl)
    ze = y * sind(ecl) + z * cosd(ecl)
    return rev(atan2d(ye, x)), atan2d(ze, math.sqrt(x * x + ye * ye))


def lst(d, lon_obs):
    """Local sidereal time in degrees."""
    N, i, w, a, e, M = _elements("Sun", d)
    gmst0 = rev(M + w + 180.0)
    ut = (d - math.floor(d)) * 24.0
    return rev(gmst0 + ut * 15.0 + lon_obs)


def alt_az(ra, dec, d, lat_obs, lon_obs):
    ha = lst(d, lon_obs) - ra
    x = cosd(ha) * cosd(dec)
    y = sind(ha) * cosd(dec)
    z = sind(dec)
    xh = x * sind(lat_obs) - z * cosd(lat_obs)
    zh = x * cosd(lat_obs) + z * sind(lat_obs)
    az = rev(atan2d(y, xh) + 180.0)
    alt = asind(zh)
    return alt, az


def position(body, ts, lat_obs, lon_obs):
    """Full topocentric data for a body at unix time ts."""
    d = day_number(ts)
    lon, lat, dist = geo_ecliptic(body, d)
    ra, dec = ecl_to_equ(lon, lat, d)
    alt, az = alt_az(ra, dec, d, lat_obs, lon_obs)
    if body == "Moon":
        alt -= asind(1.0 / dist) * cosd(alt)  # topocentric parallax
    return {"body": body, "ra": ra, "dec": dec, "alt": alt, "az": az,
            "lon": lon, "lat": lat, "dist": dist, "d": d}


def altitude(body, ts, lat_obs, lon_obs):
    return position(body, ts, lat_obs, lon_obs)["alt"]


def elongation(body, d):
    """Angular distance from the Sun (deg), signed: + east (evening), - west."""
    slon, _, _ = geo_ecliptic("Sun", d)
    lon, lat, _ = geo_ecliptic(body, d)
    sra, sdec = ecl_to_equ(slon, 0.0, d)
    ra, dec = ecl_to_equ(lon, lat, d)
    el = separation(ra, dec, sra, sdec)
    diff = rev(lon - slon)
    return el if diff < 180.0 else -el


def separation(ra1, dec1, ra2, dec2):
    c = sind(dec1) * sind(dec2) + cosd(dec1) * cosd(dec2) * cosd(ra1 - ra2)
    return acosd(c)


def magnitude(body, d):
    if body in ("Sun", "Moon"):
        if body == "Sun":
            return -26.7
        ph = moon_phase(d)
        fv = 180.0 - abs(ph["elong"])
        return -12.73 + 0.026 * fv + 4e-9 * fv ** 4
    x, y, z, r, _ = _orbit_xyz(body, d)
    _, _, R = geo_ecliptic(body, d)
    _, s, _, _ = sun_ecliptic(d)
    fv = acosd((r * r + R * R - s * s) / (2.0 * r * R))
    lg = 5.0 * math.log10(r * R)
    if body == "Mercury":
        return -0.36 + lg + 0.027 * fv + 2.2e-13 * fv ** 6
    if body == "Venus":
        return -4.34 + lg + 0.013 * fv + 4.2e-7 * fv ** 3
    if body == "Mars":
        return -1.51 + lg + 0.016 * fv
    if body == "Jupiter":
        return -9.25 + lg + 0.014 * fv
    if body == "Saturn":
        los, las, _ = geo_ecliptic("Saturn", d)
        ir, Nr = 28.06, 169.51 + 3.82e-5 * d
        B = asind(sind(las) * cosd(ir) - cosd(las) * sind(ir) * sind(los - Nr))
        return -9.0 + lg + 0.044 * fv - 2.6 * abs(sind(B)) + 1.2 * sind(B) ** 2
    if body == "Uranus":
        return -7.15 + lg + 0.001 * fv
    return -6.90 + lg + 0.001 * fv


def illumination(body, d):
    """Illuminated fraction 0..1."""
    if body == "Moon":
        return moon_phase(d)["illum"]
    if body == "Sun":
        return 1.0
    x, y, z, r, _ = _orbit_xyz(body, d)
    _, _, R = geo_ecliptic(body, d)
    _, s, _, _ = sun_ecliptic(d)
    fv = acosd((r * r + R * R - s * s) / (2.0 * r * R))
    return (1.0 + cosd(fv)) / 2.0


def moon_phase(d):
    slon, _, _ = geo_ecliptic("Sun", d)
    mlon, mlat, _ = moon_ecliptic(d)
    age = rev(mlon - slon)  # 0 new, 180 full
    elong = acosd(cosd(mlon - slon) * cosd(mlat))
    illum = (1.0 - cosd(elong)) / 2.0
    return {"age_deg": age, "elong": elong, "illum": illum,
            "age_days": age / 360.0 * 29.530589, "waxing": age < 180.0}


def moon_phase_name(age):
    names = ((22.5, "New Moon"), (67.5, "Waxing Crescent"), (112.5, "First Quarter"),
             (157.5, "Waxing Gibbous"), (202.5, "Full Moon"), (247.5, "Waning Gibbous"),
             (292.5, "Last Quarter"), (337.5, "Waning Crescent"), (360.1, "New Moon"))
    for lim, n in names:
        if age < lim:
            return n
    return "New Moon"


def compass(az):
    pts = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
    return pts[int((az + 22.5) // 45) % 8]


# Constellations along the ecliptic band (rough, by ecliptic longitude).
_ZODIAC = ((0, "Pisces"), (29, "Aries"), (53, "Taurus"), (90, "Gemini"), (118, "Cancer"),
           (138, "Leo"), (174, "Virgo"), (218, "Libra"), (241, "Scorpius"),
           (248, "Ophiuchus"), (266, "Sagittarius"), (300, "Capricornus"),
           (328, "Aquarius"), (352, "Pisces"))


def zodiac_constellation(lon):
    name = "Pisces"
    for start, n in _ZODIAC:
        if lon >= start:
            name = n
    return name


# ---------------------------------------------------------------- events in a day
H0 = {"Sun": -0.833, "Moon": 0.125}


def _crossings(body, t0, t1, lat, lon, h0, step=600):
    """Return (rises, sets, transit_ts, max_alt) for body between t0 and t1."""
    rises, sets = [], []
    prev_t, prev_a = t0, altitude(body, t0, lat, lon) - h0
    best_t, best_a = t0, prev_a
    t = t0 + step
    while t <= t1:
        a = altitude(body, t, lat, lon) - h0
        if a > best_a:
            best_t, best_a = t, a
        if (prev_a < 0) != (a < 0):
            lo, hi, alo = prev_t, t, prev_a
            for _ in range(12):
                mid = (lo + hi) / 2.0
                am = altitude(body, mid, lat, lon) - h0
                if (am < 0) == (alo < 0):
                    lo, alo = mid, am
                else:
                    hi = mid
            (rises if prev_a < 0 else sets).append((lo + hi) / 2.0)
        prev_t, prev_a = t, a
        t += step
    # refine transit
    lo, hi = best_t - step, best_t + step
    for _ in range(20):
        m1, m2 = lo + (hi - lo) / 3.0, hi - (hi - lo) / 3.0
        if altitude(body, m1, lat, lon) < altitude(body, m2, lat, lon):
            lo = m1
        else:
            hi = m2
    tt = (lo + hi) / 2.0
    return rises, sets, tt, altitude(body, tt, lat, lon)


def local_noon_ts(ts=None):
    ts = ts or time.time()
    lt = localtime(ts)
    noon = mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 12, 0, 0, 0, 0, -1))
    if lt.tm_hour < 12:
        noon -= 86400  # still "last night"
    return noon


def night_window(lat, lon, ts=None):
    """Sunset, dusk (-18), dawn (-18), sunrise for the night starting at local noon."""
    t0 = local_noon_ts(ts)
    t1 = t0 + 86400
    _, sets, _, _ = _crossings("Sun", t0, t1, lat, lon, -0.833)
    rises, _, _, _ = _crossings("Sun", t0, t1, lat, lon, -0.833)
    r18, s18, _, _ = _crossings("Sun", t0, t1, lat, lon, -18.0)
    r12, s12, _, _ = _crossings("Sun", t0, t1, lat, lon, -12.0)
    return {
        "noon": t0,
        "sunset": sets[0] if sets else None,
        "sunrise": rises[-1] if rises else None,
        "dusk": s18[0] if s18 else (s12[0] if s12 else None),
        "dawn": r18[-1] if r18 else (r12[-1] if r12 else None),
        "nautical_dusk": s12[0] if s12 else None,
        "nautical_dawn": r12[-1] if r12 else None,
    }


def body_tonight(body, lat, lon, night, min_alt=10.0):
    """Rise/transit/set within the noon-to-noon window and best dark-sky view."""
    t0 = night["noon"]
    t1 = t0 + 86400
    h0 = H0.get(body, -0.5667)
    rises, sets, tt, _ = _crossings(body, t0, t1, lat, lon, h0)
    d_start = night.get("nautical_dusk") or night.get("sunset") or t0 + 6 * 3600
    d_end = night.get("nautical_dawn") or night.get("sunrise") or t1 - 6 * 3600
    if body in ("Mercury", "Venus"):  # bright: civil twilight is enough
        d_start = night.get("sunset") or d_start
        d_end = night.get("sunrise") or d_end
        d_start += 1800
        d_end -= 1800
    best_t, best_alt, vis_from, vis_to = None, -90.0, None, None
    t = d_start
    while t <= d_end:
        a = altitude(body, t, lat, lon)
        if a > best_alt:
            best_t, best_alt = t, a
        if a >= min_alt:
            if vis_from is None:
                vis_from = t
            vis_to = t
        t += 600
    pos = position(body, best_t or tt, lat, lon)
    d = pos["d"]
    return {
        "body": body,
        "rise": rises[0] if rises else None,
        "set": sets[0] if sets else None,
        "transit": tt,
        "best_time": best_t,
        "best_alt": best_alt,
        "best_az": pos["az"],
        "visible": vis_from is not None,
        "vis_from": vis_from,
        "vis_to": vis_to,
        "mag": magnitude(body, d),
        "dist": pos["dist"],
        "ra": pos["ra"],
        "dec": pos["dec"],
        "illum": illumination(body, d),
        "elong": elongation(body, d) if body != "Sun" else 0.0,
        "constellation": zodiac_constellation(pos["lon"]),
    }


_SKY = {}


def sky_tonight(lat, lon, min_alt=10.0, ts=None):
    key = (int(local_noon_ts(ts)), round(lat, 3), round(lon, 3), min_alt)
    if key not in _SKY:
        if len(_SKY) > 20:
            _SKY.clear()
        _SKY[key] = _sky_tonight(lat, lon, min_alt, ts)
    res = dict(_SKY[key])
    d = day_number(time.time() if ts is None else ts)
    ph = moon_phase(d)
    res["moon_phase"] = ph
    res["moon_phase_name"] = moon_phase_name(ph["age_deg"])
    return res


def _sky_tonight(lat, lon, min_alt=10.0, ts=None):
    night = night_window(lat, lon, ts)
    rows = [body_tonight(b, lat, lon, night, min_alt) for b in ("Moon",) + PLANETS]
    d = day_number(time.time() if ts is None else ts)
    ph = moon_phase(d)
    return {"night": night, "bodies": rows, "moon_phase": ph,
            "moon_phase_name": moon_phase_name(ph["age_deg"])}


def heliocentric(body, d):
    """Heliocentric ecliptic longitude (deg) and distance (AU); Earth included."""
    if body == "Earth":
        lon, r, _, _ = sun_ecliptic(d)
        return rev(lon + 180.0), r
    x, y, z, r, _ = _orbit_xyz(body, d)
    lon = atan2d(y, x)
    lat = atan2d(z, math.sqrt(x * x + y * y))
    lon, lat, r = _perturb(body, d, lon, lat, r)
    return rev(lon), r


PERIOD_YEARS = {"Mercury": 0.2408, "Venus": 0.6152, "Earth": 1.0, "Mars": 1.8809, "Jupiter": 11.862,
                "Saturn": 29.457, "Uranus": 84.02, "Neptune": 164.8}
