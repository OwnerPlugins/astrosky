# -*- coding: utf-8 -*-
"""Observing forecast for the next nights (Open-Meteo clouds + 7Timer seeing/transparency + Moon)
and the aurora probability at the observer's place (NOAA SWPC OVATION model)."""
from __future__ import division

import time

from . import astro_calc as A

# 7Timer scales: seeing 1 (< 0.5") ... 8 (> 2.5"), transparency 1 (best) ... 8
SEEING = {1: '< 0.5"', 2: '0.5-0.75"', 3: '0.75-1"', 4: '1-1.25"', 5: '1.25-1.5"', 6: '1.5-2"', 7: '2-2.5"', 8: '> 2.5"'}


def _nearest(rows, ts, max_dt=5400):
    best = None
    for r in rows:
        dt = abs(r["ts"] - ts)
        if dt <= max_dt and (best is None or dt < best[0]):
            best = (dt, r)
    return best[1] if best else None


def hour_score(h):
    """0-10 for one hour of dark sky: clouds first, then Moon, seeing, transparency and humidity."""
    if h.get("cloud") is None:
        return None
    s = 10.0 * (1.0 - h["cloud"] / 100.0) ** 1.3
    if h.get("moon_alt", -1) > 0:
        s -= 4.0 * h.get("moon_illum", 0) * min(1.0, 0.3 + h["moon_alt"] / 40.0)
    if h.get("seeing"):
        s -= max(0, h["seeing"] - 3) * 0.4
    if h.get("transp"):
        s -= max(0, h["transp"] - 3) * 0.4
    if h.get("hum") is not None and h["hum"] > 90:
        s -= 1.0
    return max(0.0, min(10.0, s))


def nights(lat, lon, meteo, seeing, n=3, now=None):
    """[{night, hours:[...], score, best:(t0, t1) or None}] for tonight and the next n-1 nights.
    meteo: rows of sources.sky_conditions; seeing: rows of sources.seeing_7timer (may be empty)."""
    now = now or time.time()
    out = []
    first = A.night_window(lat, lon, now)
    end = first.get("dawn") or first.get("sunrise")
    base = now + 86400 if end and end < now else now  # in the morning "tonight" is the coming night
    for k in range(n):
        night = A.night_window(lat, lon, base + k * 86400)
        t0 = night.get("dusk") or night.get("nautical_dusk") or night.get("sunset")
        t1 = night.get("dawn") or night.get("nautical_dawn") or night.get("sunrise")
        if not t0 or not t1:
            out.append({"night": night, "hours": [], "score": None, "best": None})
            continue
        hours = []
        t = (int(t0) // 3600 + 1) * 3600
        if k == 0:
            t = max(t, (int(now) // 3600) * 3600)
        while t <= t1:
            h = {"ts": t}
            m = _nearest(meteo, t, 1800)
            if m:
                h.update({"cloud": m["cloud"], "low": m["low"], "mid": m["mid"], "high": m["high"],
                          "hum": m["hum"], "temp": m["temp"]})
            s = _nearest(seeing, t)
            if s:
                h["seeing"], h["transp"] = s.get("seeing"), s.get("transparency")
            mp = A.position("Moon", t, lat, lon)
            h["moon_alt"] = mp["alt"]
            h["moon_illum"] = A.moon_phase(A.day_number(t))["illum"]
            h["score"] = hour_score(h)
            hours.append(h)
            t += 3600
            time.sleep(0)
        sc = [h["score"] for h in hours if h["score"] is not None]
        # best window: longest run of hours scoring 6 or more
        best, run = None, []
        for h in hours + [{"score": None}]:
            if h["score"] is not None and h["score"] >= 6:
                run.append(h["ts"])
            else:
                if run and (best is None or len(run) > len(best)):
                    best = run
                run = []
        out.append({"night": night, "hours": hours, "score": (sum(sc) / len(sc)) if sc else None,
                    "best": (best[0], best[-1] + 3600) if best else None, "dark": (t0, t1)})
    return out


# ------------------------------------------------------------ aurora (NOAA OVATION)
def aurora_local(data, lat, lon):
    """Probability (%) of aurora overhead and the best value in view (up to ~800 km towards the pole),
    from the OVATION grid {"coordinates": [[lon 0-359, lat -90..90, %], ...]}."""
    grid = {}
    for c in data.get("coordinates", []):
        try:
            grid[(int(c[0]) % 360, int(c[1]))] = float(c[2])
        except (TypeError, ValueError, IndexError):
            continue
    if not grid:
        return None
    lo, la = int(round(lon)) % 360, int(round(lat))
    here = grid.get((lo, la), 0.0)
    step = 1 if lat >= 0 else -1
    view, where = here, 0
    for dl in range(0, 8):
        for dx in (-6, -3, 0, 3, 6):
            v = grid.get(((lo + dx) % 360, la + step * dl), 0.0)
            # far parts of the oval are only low on the horizon: count them a little less
            v *= 1.0 - dl * 0.06
            if v > view:
                view, where = v, dl
    return {"here": here, "view": view, "dist_deg": where, "time": data.get("Forecast Time") or data.get("Observation Time")}


def aurora_text(a, lat, _):
    """Short description for the screens and the pop-up."""
    if not a:
        return _("Aurora: no data")
    side = _("north") if lat >= 0 else _("south")
    if a["here"] >= 10:
        return _("Aurora possible overhead (%d%%)") % round(a["here"])
    if a["view"] >= 10:
        return _("Aurora possible low on the %s horizon (%d%%)") % (side, round(a["view"]))
    if a["view"] >= 3:
        return _("Aurora: small chance on the %s horizon (%d%%)") % (side, round(a["view"]))
    return _("Aurora: not expected from your place")
