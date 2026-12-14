# -*- coding: utf-8 -*-
"""
AstroSky - webif.py
A page served by OpenWebif at http://<receiver>/astrosky : tonight's sky,
planets, events, object of the night, satellite passes and eclipses.
"""
from __future__ import division

import time

from twisted.internet.threads import deferToThread
from twisted.web import resource, server

from . import _, log
from . import astro_calc as A
from . import events as EV

CSS = """
body{background:#0a0f1e;color:#e8ecf5;font-family:sans-serif;margin:0;padding:12px}
h1{color:#ffcc66;margin:4px 0}h2{color:#ffcc66;border-bottom:1px solid #ffcc66;padding-bottom:4px;margin-top:26px}
.sub{color:#8a94b0}table{border-collapse:collapse;width:100%}td,th{padding:6px 8px;border-bottom:1px solid #263354;text-align:left}
th{color:#8a94b0;font-weight:normal}.ok{color:#66dd88}.no{color:#8a94b0}.card{background:#141b30;border-radius:10px;padding:12px;margin:10px 0}
"""


def esc(t):
    return (u"%s" % t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def hm(ts):
    return time.strftime("%H:%M", time.localtime(ts)) if ts else "--:--"


def dstr(ts):
    return time.strftime("%d/%m %H:%M", time.localtime(ts))


def build_page():
    from .plugin import cfg, lat_lon, body_name, ev_title, ev_text, compute_passes, dso_title
    from . import deepsky as D
    lat, lon = lat_lon()
    sky = A.sky_tonight(lat, lon, float(cfg.min_alt.value))
    n = sky["night"]
    ph = sky["moon_phase"]
    H = [u"<!DOCTYPE html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>",
         u"<title>AstroSky</title><style>%s</style></head><body>" % CSS,
         u"<h1>AstroSky</h1><div class='sub'>%s &nbsp; %.4f, %.4f &nbsp; - &nbsp; %s</div>" % (
             esc(cfg.city.value), lat, lon, time.strftime("%d/%m/%Y %H:%M")),
         u"<div class='card'>%s<br>%s</div>" % (
             esc(_("Dark sky from %s to %s") % (hm(n["dusk"]), hm(n["dawn"])) if n["dusk"] else ""),
             esc(_("Moon: %s, %d%% lit") % (_(sky["moon_phase_name"]), round(ph["illum"] * 100))))]
    # planets
    H.append(u"<h2>%s</h2><table><tr><th>%s</th><th>%s</th><th>%s</th><th>%s</th><th>%s</th></tr>" % tuple(
        esc(x) for x in (_("Tonight"), _("Object"), _("Rise"), _("Set"), _("Best view"), _("Mag"))))
    for b in sky["bodies"]:
        cls = "ok" if b["visible"] else "no"
        best = u"%s %d° %s" % (hm(b["best_time"]), b["best_alt"], _(A.compass(b["best_az"]))) if b["visible"] else "-"
        H.append(u"<tr class='%s'><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%.1f</td></tr>" % (
            cls, esc(body_name(b["body"])), hm(b["rise"]), hm(b["set"]), esc(best), b["mag"]))
    H.append(u"</table>")
    # object of the night + best deep sky
    try:
        objs = D.tonight(lat, lon, n)
        o = D.object_of_the_night(objs)
        if o:
            H.append(u"<h2>%s</h2><div class='card'><b>%s</b> - mag %.1f - %s %d° %s - %s</div>" % (
                esc(_("Object of the night")), esc(dso_title(o)), o["mag"], hm(o["best_t"]), o["best_alt"],
                esc(_(A.compass(o["best_az"]))), esc(_(o["instrument"]))))
            H.append(u"<table>")
            for x in objs[:12]:
                H.append(u"<tr><td>%s</td><td>mag %.1f</td><td>%s %d° %s</td><td>%s</td></tr>" % (
                    esc(dso_title(x)), x["mag"], hm(x["best_t"]), x["best_alt"], esc(_(A.compass(x["best_az"]))),
                    esc(_(x["instrument"]))))
            H.append(u"</table>")
    except Exception:
        log("webif deepsky", tb=True)
    # satellites
    try:
        ps = [p for p in compute_passes(lat, lon, 3) if p.visible]
        H.append(u"<h2>%s</h2><table>" % esc(_("Satellites: visible passes")))
        for p in ps[:12]:
            H.append(u"<tr><td>%s</td><td>%s</td><td>%s %s &rarr; %d° &rarr; %s</td><td>mag %.1f</td></tr>" % (
                dstr(p.vis_from[0]), esc(p.name), hm(p.vis_from[0]), esc(_(A.compass(p.vis_from[2]))),
                p.max_alt, esc(_(A.compass(p.vis_to[2]))), p.mag))
        if not ps:
            H.append(u"<tr><td class='no'>%s</td></tr>" % esc(_("No visible passes in the next 3 days.")))
        H.append(u"</table>")
    except Exception:
        log("webif passes", tb=True)
    # events
    H.append(u"<h2>%s</h2><table>" % esc(_("Sky events")))
    for e in EV.upcoming(lat, lon, 31):
        H.append(u"<tr><td>%s</td><td>%s</td><td class='no'>%s</td></tr>" % (dstr(e["time"]), esc(ev_title(e)), esc(ev_text(e))))
    H.append(u"</table>")
    # eclipses
    try:
        from . import eclipses as X
        H.append(u"<h2>%s</h2><table>" % esc(_("Eclipses")))
        for e in X.find(time.time() - 86400, 3):
            X.local(e, lat, lon)
            vis = bool(e.get("local")) if e["solar"] else e.get("moon_alt", -1) > 0
            H.append(u"<tr class='%s'><td>%s</td><td>%s - %s</td><td>%s</td></tr>" % (
                "ok" if vis else "no", time.strftime("%d/%m/%Y", time.localtime(e["time"])), esc(_(e["kind"])),
                esc(_(e["sub"])), esc(_("visible from here") if vis else _("not visible from here"))))
        H.append(u"</table>")
    except Exception:
        log("webif eclipses", tb=True)
    H.append(u"<p class='sub'>AstroSky - %s</p></body></html>" % time.strftime("%H:%M:%S"))
    return u"\n".join(H).encode("utf-8")


class AstroWeb(resource.Resource):
    isLeaf = True

    def render_GET(self, request):
        request.setHeader(b"content-type", b"text/html; charset=utf-8")

        def ok(page):
            request.write(page)
            request.finish()

        def err(f):
            log("webif: %s" % f.getErrorMessage())
            request.write(b"<html><body>AstroSky: error, see the log</body></html>")
            request.finish()
        deferToThread(build_page).addCallbacks(ok, err)
        return server.NOT_DONE_YET


def register():
    """OpenWebif reads external pages from the WebInterface 'Toplevel' hook when its server starts,
    so this runs while the plugins are loaded, before the web server is up."""
    for mod in ("Plugins.Extensions.WebInterface.WebChilds.Toplevel",
                "Plugins.Extensions.OpenWebif.WebChilds.Toplevel"):
        try:
            m = __import__(mod, fromlist=["addExternalChild"])
            m.addExternalChild(("astrosky", AstroWeb(), "AstroSky", "1", True, "_self"))
            log("webif: page registered at /astrosky via %s" % mod)
            return True
        except Exception as e:
            err = e
    log("webif: OpenWebif not available (%r)" % err)
    return False
