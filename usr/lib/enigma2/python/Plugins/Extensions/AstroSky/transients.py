# -*- coding: utf-8 -*-
"""Bright supernovae (Latest Supernovae, D. Bishop - Rochester / Purdue) and recent galactic novae
(K. Mukai, NASA GSFC): parsing and visibility from the observer's place."""
from __future__ import division

import calendar
import re
import time

from . import astro_calc as A

SN_URLS = ("https://www.rochesterastronomy.org/snimages/snactive.html",
           "https://www.physics.purdue.edu/brightsupernovae/snimages/snactive.html")
NOVA_URL = "https://asd.gsfc.nasa.gov/Koji.Mukai/novae/novae.html"

_RA = r"(\d{1,2})[: ](\d\d)[: ](\d\d(?:\.\d+)?)"
_DE = r"([+-]\d{1,2})[: ](\d\d)[: ](\d\d(?:\.\d+)?)"


def _deg(h, m, s, hours=False):
    sign = -1.0 if str(h).strip().startswith("-") else 1.0
    v = abs(float(h)) + float(m) / 60.0 + float(s) / 3600.0
    return sign * v * (15.0 if hours else 1.0)


def _text(html):
    t = re.sub(r"(?i)<br\s*/?>|</t[dh]>", " | ", html)
    t = re.sub(r"<[^>]+>", "", t)
    return t.replace("&nbsp;", " ").replace("&amp;", "&")


def _date(s):
    try:
        return calendar.timegm(time.strptime(s.replace("-", "/"), "%Y/%m/%d"))
    except ValueError:
        return None


SN_LINE = re.compile(r"^\s*(?:SN\s*)?(\S+)\s+(.*?)\s+" + _RA + r"\s+" + _DE + r"\s+(.*?)\s+(\d{1,2}\.\d+)(\*?)\s+"
                     r"(\d{4}/\d\d/\d\d)\s+(\S+)(.*)$")


def parse_supernovae(html, max_mag=16.0):
    """[{name, host, ra, dec, mag, old, last, type, max_mag, first}] from the 'active SN' page."""
    out = []
    for line in _text(html).splitlines():
        m = SN_LINE.match(line)
        if not m:
            continue
        g = m.groups()
        mag = float(g[9])
        if mag > max_mag:
            continue
        rest = g[13]
        dates = re.findall(r"\d{4}/\d\d/\d\d", rest)
        mx = re.findall(r"\s(\d{1,2}\.\d+)\s", rest + " ")
        out.append({"kind": "sn", "name": g[0], "host": g[1].strip(" |"),
                    "ra": _deg(g[2], g[3], g[4], True), "dec": _deg(g[5], g[6], g[7]),
                    "mag": mag, "old": bool(g[10]), "last": _date(g[11]), "type": g[12],
                    "max_mag": float(mx[0]) if mx else mag, "first": _date(dates[-1]) if dates else None})
    out.sort(key=lambda x: x["mag"])
    return out


def parse_novae(html, days=120):
    """Galactic novae discovered in the last days: [{name, ra, dec, mag (peak), first}]."""
    out = []
    now = time.time()
    for block in re.split(r"(?i)<tr[\s>]", html)[1:]:
        t = _text(block)
        pos = re.search(_RA + r"\s*\|?\s*" + _DE, t)
        day = re.search(r"(20\d\d)-(\d\d)-(\d\d)", t)
        if not pos or not day:
            continue
        first = _date(day.group(0))
        if not first or now - first > days * 86400:
            continue
        after = t[day.end():]
        pk = re.search(r"(\d{1,2}\.\d)", after)
        cells = [c.strip() for c in t.split("|") if c.strip()]
        name = cells[0] if cells else "?"
        g = pos.groups()
        out.append({"kind": "nova", "name": name, "host": "", "ra": _deg(g[0], g[1], g[2], True),
                    "dec": _deg(g[3], g[4], g[5]), "mag": float(pk.group(1)) if pk else 99.0, "old": False,
                    "first": first, "type": "Nova"})
    out.sort(key=lambda x: -x["first"])
    return out


def tonight(obj, lat, lon, night):
    """Best altitude in the dark hours: (time, alt, az) or None."""
    t0 = night.get("dusk") or night.get("sunset")
    t1 = night.get("dawn") or night.get("sunrise")
    if not t0 or not t1:
        return None
    best = None
    t = t0
    while t <= t1:
        alt, az = A.alt_az(obj["ra"], obj["dec"], A.day_number(t), lat, lon)
        if best is None or alt > best[1]:
            best = (t, alt, az)
        t += 1800
    return best
