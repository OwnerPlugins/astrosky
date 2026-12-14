# -*- coding: utf-8 -*-
"""AstroSky - deepsky.py: Messier objects visible tonight and the object of the night."""
from __future__ import division

import time

from . import astro_calc as A
from .messier_data import MESSIER

TYPE_NAMES = {"G": "Galaxy", "GCl": "Globular cluster", "OCl": "Open cluster", "PN": "Planetary nebula",
              "Neb": "Nebula", "HII": "Emission nebula", "Cl+N": "Star cluster with nebula",
              "SNR": "Supernova remnant", "RfN": "Reflection nebula", "*Ass": "Star cloud",
              "**": "Double star", "Other": "Asterism"}

CONST_NAMES = {"And": "Andromeda", "Aqr": "Aquarius", "Aur": "Auriga", "CMa": "Canis Major", "CVn": "Canes Venatici",
               "Cap": "Capricornus", "Cas": "Cassiopeia", "Cet": "Cetus", "Cnc": "Cancer", "Com": "Coma Berenices",
               "Cyg": "Cygnus", "Dra": "Draco", "Gem": "Gemini", "Her": "Hercules", "Hya": "Hydra", "Leo": "Leo",
               "Lep": "Lepus", "Lyr": "Lyra", "Mon": "Monoceros", "Oph": "Ophiuchus", "Ori": "Orion",
               "Peg": "Pegasus", "Per": "Perseus", "Psc": "Pisces", "Pup": "Puppis", "Sco": "Scorpius",
               "Sct": "Scutum", "Se1": "Serpens", "Se2": "Serpens", "Sge": "Sagitta", "Sgr": "Sagittarius",
               "Tau": "Taurus", "Tri": "Triangulum", "UMa": "Ursa Major", "Vir": "Virgo", "Vul": "Vulpecula"}


def instrument(mag, size):
    if mag <= 4.5:
        return "naked eye"
    if mag <= 7.5 or (mag <= 8.0 and size > 20):
        return "binoculars"
    if mag <= 9.5:
        return "small telescope"
    return "telescope 150 mm+"


_CACHE = {}


def tonight(lat, lon, night, min_alt=20.0):
    key = (int(night.get("noon") or 0), round(lat, 2), round(lon, 2), min_alt)
    if key not in _CACHE:
        if len(_CACHE) > 10:
            _CACHE.clear()
        _CACHE[key] = _tonight(lat, lon, night, min_alt)
    return list(_CACHE[key])


def _tonight(lat, lon, night, min_alt=20.0):
    """Every Messier object reaching min_alt in the dark hours of the given night."""
    t0 = night.get("dusk") or night.get("nautical_dusk") or night.get("sunset")
    t1 = night.get("dawn") or night.get("nautical_dawn") or night.get("sunrise")
    if not t0 or not t1:
        return []
    times = []
    t = t0
    while t <= t1:
        times.append((t, A.day_number(t)))
        t += 1200
    out = []
    for m in MESSIER:
        time.sleep(0)
        num, ident, typ, ra_h, dec, const, size, mag, name = m
        best, vis_from, vis_to = None, None, None
        for t, d in times:
            alt, az = A.alt_az(ra_h * 15.0, dec, d, lat, lon)
            if best is None or alt > best[1]:
                best = (t, alt, az)
            if alt >= min_alt:
                if vis_from is None:
                    vis_from = t
                vis_to = t
        if vis_from is None:
            continue
        score = best[1] / 90.0 * 40 + (10.0 - mag) * 6 + min(size, 60) / 60.0 * 10 + (10 if name else 0)
        out.append({"m": num, "id": ident, "type": typ, "ra": ra_h, "dec": dec, "const": const,
                    "size": size, "mag": mag, "name": name, "best_t": best[0], "best_alt": best[1],
                    "best_az": best[2], "vis_from": vis_from, "vis_to": vis_to, "score": score,
                    "instrument": instrument(mag, size)})
    out.sort(key=lambda o: -o["score"])
    return out


def object_of_the_night(objs, ts=None):
    """One of the five best objects, a different one every day."""
    if not objs:
        return None
    top = objs[:5]
    day = int((ts or time.time()) // 86400)
    return top[day % len(top)]
