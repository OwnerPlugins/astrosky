# -*- coding: utf-8 -*-
"""Details of the planets for the telescope (Meeus, Astronomical Algorithms, 2nd ed.):
Galilean moons (ch. 44, lower accuracy), Jupiter central meridian and Great Red Spot transits (ch. 43),
Saturn's rings tilt (ch. 45), Mars central meridian (IAU rotation model)."""
from __future__ import division

import math

from . import astro_calc as A

MOONS = ("Io", "Europa", "Ganymede", "Callisto")
# Great Red Spot, System II longitude: 91° on 2026-06-01 drifting +1.75° per month (JUPOS trend)
GRS_LON0, GRS_T0, GRS_DRIFT = 91.0, 1780272000.0, 1.75 / 30.44


def _s(x):
    return math.sin(math.radians(x))


def _c(x):
    return math.cos(math.radians(x))


def jupiter(ts):
    """Galilean moons and System II central meridian at unix time ts.
    Returns dict: moons [(name, X, Y, front)] in Jupiter radii (X > 0 = east in the sky, Y > 0 = north),
    cm2 (System II central meridian), de (Earth's jovicentric declination)."""
    d = ts / 86400.0 + 2440587.5 - 2451545.0
    V = 172.74 + 0.00111588 * d
    M = 357.529 + 0.9856003 * d
    N = 20.020 + 0.0830853 * d + 0.329 * _s(V)
    J = 66.115 + 0.9025179 * d - 0.329 * _s(V)
    Aa = 1.915 * _s(M) + 0.020 * _s(2 * M)
    B = 5.555 * _s(N) + 0.168 * _s(2 * N)
    K = J + Aa - B
    R = 1.00014 - 0.01671 * _c(M) - 0.00014 * _c(2 * M)
    r = 5.20872 - 0.25208 * _c(N) - 0.00611 * _c(2 * N)
    delta = math.sqrt(r * r + R * R - 2 * r * R * _c(K))
    psi = math.degrees(math.asin(R / delta * _s(K)))
    lam = 34.35 + 0.083091 * d + 0.329 * _s(V) + B
    ds = 3.12 * _s(lam + 42.8)
    de = ds - 2.22 * _s(psi) * _c(lam + 22) - 1.30 * (r - delta) / delta * _s(lam - 100.5)
    t = d - delta / 173.0
    w2 = (187.23 + 870.1869088 * t + psi - B) % 360.0
    u1 = 163.8069 + 203.4058646 * t + psi - B
    u2 = 358.4140 + 101.2916335 * t + psi - B
    u3 = 5.7176 + 50.2345180 * t + psi - B
    u4 = 224.8092 + 21.4879800 * t + psi - B
    G = 331.18 + 50.310482 * t
    H = 87.45 + 21.569231 * t
    c1, c2 = 0.473 * _s(2 * (u1 - u2)), 1.065 * _s(2 * (u2 - u3))
    c3, c4 = 0.165 * _s(G), 0.843 * _s(H)
    r1 = 5.9057 - 0.0244 * _c(2 * (u1 - u2))
    r2 = 9.3966 - 0.0882 * _c(2 * (u2 - u3))
    r3 = 14.9883 - 0.0216 * _c(G)
    r4 = 26.3627 - 0.1939 * _c(H)
    moons = []
    for name, u, rr in zip(MOONS, (u1 + c1, u2 + c2, u3 + c3, u4 + c4), (r1, r2, r3, r4)):
        X = rr * _s(u)
        Y = -rr * _c(u) * _s(de)
        moons.append((name, -X, Y, _c(u) > 0))
    return {"moons": moons, "cm2": w2, "de": de}


def grs_longitude(ts):
    return (GRS_LON0 + (ts - GRS_T0) / 86400.0 * GRS_DRIFT) % 360.0


def grs_transits(t0, t1):
    """Great Red Spot transits of the central meridian between t0 and t1 (unix times)."""
    out = []
    t = t0
    rate = 870.27 / 86400.0  # degrees of System II per second
    while t < t1:
        diff = (grs_longitude(t) - jupiter(t)["cm2"]) % 360.0
        tt = t + diff / rate
        if tt >= t1:
            break
        out.append(tt)
        t = tt + 3600.0
    return out


def jupiter_events(t0, t1, step=120.0):
    """Moon transits across the disc and occultations behind it: [(time, moon, kind)],
    kind = transit start/end, hidden/reappears (shadows are not computed)."""
    out = []
    prev = None
    t = t0
    while t <= t1:
        st = {}
        for name, X, Y, front in jupiter(t)["moons"]:
            on = X * X + (Y * 1.07) ** 2 < 1.0
            st[name] = ("transit" if front else "hidden") if on else ""
        if prev:
            for n in MOONS:
                if st[n] != prev[n]:
                    if prev[n] == "transit":
                        out.append((t, n, "transit_end"))
                    elif prev[n] == "hidden":
                        out.append((t, n, "reappears"))
                    if st[n] == "transit":
                        out.append((t, n, "transit_start"))
                    elif st[n] == "hidden":
                        out.append((t, n, "disappears"))
        prev = st
        t += step
    return out


def saturn_rings(ts):
    """Tilt of Saturn's rings towards the Earth (B, degrees; > 0 = north face visible)."""
    d = A.day_number(ts)
    T = (ts / 86400.0 + 2440587.5 - 2451545.0) / 36525.0
    lon, lat, dist = A.geo_ecliptic("Saturn", d)
    i = 28.075216 - 0.012998 * T + 0.000004 * T * T
    om = 169.508470 + 1.394681 * T + 0.000412 * T * T
    sb = _s(i) * _c(lat) * _s(lon - om) - _c(i) * _s(lat)
    return math.degrees(math.asin(sb))


def mars_cm(ts):
    """Mars central meridian (planetographic longitude, degrees) and sub-Earth latitude."""
    d = A.day_number(ts)
    lon, lat, dist = A.geo_ecliptic("Mars", d)
    ra, dec = A.ecl_to_equ(lon, lat, d)
    dd = ts / 86400.0 + 2440587.5 - 2451545.0 - dist * 0.0057755  # light time
    W = 176.630 + 350.89198226 * dd
    a0, d0 = 317.681, 52.887
    p = (_c(d0) * _c(a0), _c(d0) * _s(a0), _s(d0))
    q = (-_s(a0), _c(a0), 0.0)
    pq = (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])
    x = tuple(q[k] * _c(W) + pq[k] * _s(W) for k in range(3))
    y = (p[1] * x[2] - p[2] * x[1], p[2] * x[0] - p[0] * x[2], p[0] * x[1] - p[1] * x[0])
    s = (-_c(dec) * _c(ra), -_c(dec) * _s(ra), -_s(dec))  # from Mars to the Earth
    east = math.degrees(math.atan2(sum(s[k] * y[k] for k in range(3)), sum(s[k] * x[k] for k in range(3))))
    lat_e = math.degrees(math.asin(max(-1.0, min(1.0, sum(s[k] * p[k] for k in range(3))))))
    return (-east) % 360.0, lat_e
