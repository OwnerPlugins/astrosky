# -*- coding: utf-8 -*-
"""Stars, constellation figures and names for the sky domes (data in skydata.py)."""
from __future__ import division

import math

from . import astro_calc as A

_PRE = {}


def _prepared():
    """sin/cos of the catalogue coordinates, computed once."""
    if not _PRE:
        from . import skydata as SD
        rad = math.radians
        _PRE["stars"] = [(rad(r), math.sin(rad(d)), math.cos(rad(d)), m, bv) for r, d, m, bv in SD.STARS]
        _PRE["figs"] = [(name, rank, (rad(lab[0]), math.sin(rad(lab[1])), math.cos(rad(lab[1]))),
                         [[(rad(r), math.sin(rad(d)), math.cos(rad(d))) for r, d in pl] for pl in lines])
                        for name, rank, lab, lines in SD.FIGURES]
    return _PRE


def _star_col(m, bv, alt):
    if bv < 0.0:
        rgb = (175, 200, 255)
    elif bv < 0.5:
        rgb = (225, 232, 255)
    elif bv < 1.0:
        rgb = (255, 244, 215)
    else:
        rgb = (255, 210, 165)
    a = 255 if m < 3.5 else int(255 - (m - 3.5) * 70)
    if alt < 12:  # extinction near the horizon
        a = int(a * (0.35 + 0.65 * alt / 12.0))
    return bytes(rgb + (max(60, a),))


def render_lines(path, ts, lat, lon, size=320, dome=640, R=300.0, tracks=None,
                 lines=True, max_mag=5.0, max_labels=24):
    """Stars down to max_mag, the 88 constellation figures and their names for the sky dome (transparent PNG).
    Returns [(name, x, y)] label positions (dome coordinates) for the figures above the horizon."""
    from .solar_draw import Canvas
    pre = _prepared()
    d = A.day_number(ts)
    lst = math.radians(A.lst(d, lon))
    sl, cl = math.sin(math.radians(lat)), math.cos(math.radians(lat))
    c = dome / 2.0
    k = R / 90.0
    sin, cos, atan2, asin, deg = math.sin, math.cos, math.atan2, math.asin, math.degrees

    def proj(ra, sd, cd):
        ha = lst - ra
        x = cos(ha) * cd
        y = sin(ha) * cd
        xh = x * sl - sd * cl
        zh = x * cl + sd * sl
        alt = deg(asin(max(-1.0, min(1.0, zh))))
        az = atan2(y, xh) + math.pi
        r = k * (90.0 - max(alt, 0.0))
        return c - r * sin(az), c - r * cos(az), alt

    cv = Canvas(size, dome)
    labels = []
    if max_mag > 0:
        for ra, sd, cd, m, bv in pre["stars"]:
            if m > max_mag:
                break  # sorted by magnitude
            x, y, alt = proj(ra, sd, cd)
            if alt <= 0:
                continue
            col = _star_col(m, bv, alt)
            if m < 3.0:
                cv.disc(x, y, 1.7, col)
            elif m < 4.0:
                cv.disc(x, y, 1.1, col)
            else:
                cv.px(x, y, col)
    if lines:
        cands = []
        for name, rank, lab, figs in pre["figs"]:
            drawn = False
            for pl in figs:
                pts = [proj(*p) for p in pl]
                for a, b in zip(pts, pts[1:]):
                    if a[2] > -2 and b[2] > -2:
                        cv.line(a[0], a[1], b[0], b[1], (110, 140, 210, 170))
                        drawn = True
            if drawn and rank < 9:
                x, y, alt = proj(*lab)
                if alt > 10:
                    cands.append((rank, -alt, name, x, y))
        cands.sort()
        for rank, malt, name, x, y in cands:
            if len(labels) >= max_labels:
                break
            if all((x - lx) ** 2 + (y - ly) ** 2 > (dome * 0.07) ** 2 for n, lx, ly in labels):
                labels.append((name, x, y))
    # satellite tracks and marked objects: (label, [(alt, az), ...], rgba)
    for label, pts, col in tracks or ():
        xy = [(c - R * (90.0 - max(a, 0)) / 90.0 * math.sin(math.radians(z)),
               c - R * (90.0 - max(a, 0)) / 90.0 * math.cos(math.radians(z))) for a, z in pts if a > -1]
        if len(xy) == 1:
            x, y = xy[0]
            for k in range(0, 360, 10):  # small circle marker
                cv.line(x + 11 * math.cos(math.radians(k)), y + 11 * math.sin(math.radians(k)),
                        x + 11 * math.cos(math.radians(k + 10)), y + 11 * math.sin(math.radians(k + 10)), col, width=2)
            labels.insert(0, (label, x + 6, y - 2))
        elif len(xy) > 1:
            cv.poly(xy, col, dash=5, width=2)
            k = len(xy) // 2
            labels.insert(0, (label, xy[k][0], xy[k][1]))
    cv.save(path)
    return labels
