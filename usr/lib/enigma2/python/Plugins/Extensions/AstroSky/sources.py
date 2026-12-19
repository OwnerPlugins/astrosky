#!/usr/bin/python
# -*- coding: utf-8 -*-
"""
AstroSky - sources.py
Online data with a small JSON cache in /tmp/AstroSky.
All functions are blocking: call them through deferToThread.
"""
from __future__ import division

import json
import os
import re
import ssl
import time
import calendar
from xml.etree import ElementTree as ET

try:
    from urllib.request import Request, urlopen
    from urllib.parse import quote
except ImportError:  # pragma: no cover
    from urllib2 import Request, urlopen
    from urllib import quote

CACHE_DIR = "/tmp/AstroSky"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

NEWS_FEEDS = (
    ("NASA", "https://www.nasa.gov/feed/"),
    ("ESA Space Science", "https://www.esa.int/rssfeed/Our_Activities/Space_Science"),
    ("Media INAF", "https://www.media.inaf.it/feed/"),
    ("Universe Today", "https://www.universetoday.com/feed"),
    ("Space.com", "https://www.space.com/feeds/all"),
    ("EarthSky", "https://earthsky.org/feed/"),
    ("Star Walk (IT)", "html:https://starwalk.space/it/news"),
    ("NASA Science", "https://science.nasa.gov/feed/"),
    ("NASA Image of the Day", "https://www.nasa.gov/feeds/iotd-feed/"),
    ("ESA Top News", "https://www.esa.int/rssfeed/TopNews"),
    ("ASI - Agenzia Spaziale Italiana", "https://www.asi.it/feed/"),
    ("Coelum Astronomia", "https://www.coelum.com/feed"),
    ("Astronomia.com", "https://www.astronomia.com/feed/"),
    ("Phys.org Astronomy", "https://phys.org/rss-feed/space-news/astronomy/"),
    ("ScienceDaily Space", "https://www.sciencedaily.com/rss/space_time.xml"),
    ("Spaceflight Now", "https://spaceflightnow.com/feed/"),
    ("NASA JPL", "https://www.jpl.nasa.gov/feeds/news/"),
    ("Planetary Society", "https://www.planetary.org/rss/articles"),
    ("Astronomy Magazine", "https://www.astronomy.com/feed/"),
)

LIVE_IMAGES = (
    ("Sun - SDO AIA 193 (corona)", "https://sdo.gsfc.nasa.gov/assets/img/latest/latest_1024_0193.jpg"),
    ("Sun - SDO AIA 304 (chromosphere)", "https://sdo.gsfc.nasa.gov/assets/img/latest/latest_1024_0304.jpg"),
    ("Sun - SDO AIA 171", "https://sdo.gsfc.nasa.gov/assets/img/latest/latest_1024_0171.jpg"),
    ("Sun - SDO HMI sunspots", "https://sdo.gsfc.nasa.gov/assets/img/latest/latest_1024_HMIIF.jpg"),
    ("Sun - SDO HMI magnetogram", "https://sdo.gsfc.nasa.gov/assets/img/latest/latest_1024_HMIB.jpg"),
    ("SOHO LASCO C2 (CME)", "https://soho.nascom.nasa.gov/data/realtime/c2/1024/latest.jpg"),
    ("SOHO LASCO C3 (CME)", "https://soho.nascom.nasa.gov/data/realtime/c3/1024/latest.jpg"),
    ("Aurora forecast - North", "https://services.swpc.noaa.gov/images/animations/ovation/north/latest.jpg"),
    ("Aurora forecast - South", "https://services.swpc.noaa.gov/images/animations/ovation/south/latest.jpg"),
)


def _ctx(verify=True):
    if verify:
        return ssl.create_default_context()
    c = ssl.create_default_context()
    c.check_hostname = False
    c.verify_mode = ssl.CERT_NONE
    return c


def _log(msg):
    try:
        from . import log
        log(msg)
    except Exception:
        print("[AstroSky]", msg)


def fetch(url, timeout=15, binary=False):
    try:
        return _fetch(url, timeout, binary)
    except Exception as e:
        _log("fetch FAILED %s : %r" % (url, e))
        raise


def _fetch(url, timeout=15, binary=False):
    req = Request(url, headers={"User-Agent": UA, "Accept-Language": "it-IT,it;q=0.9,en;q=0.8",
                                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,"
                                          "application/json,image/*,*/*;q=0.8"})
    try:
        data = urlopen(req, timeout=timeout, context=_ctx(True)).read()
    except ssl.SSLError:
        # old CA bundles on some images
        data = urlopen(req, timeout=timeout, context=_ctx(False)).read()
    except Exception as e:
        if "CERTIFICATE" in str(e).upper():
            data = urlopen(req, timeout=timeout, context=_ctx(False)).read()
        else:
            raise
    return data if binary else data.decode("utf-8", "replace")


def _cache_path(key):
    if not os.path.isdir(CACHE_DIR):
        os.makedirs(CACHE_DIR)
    return os.path.join(CACHE_DIR, re.sub(r"[^A-Za-z0-9_.-]", "_", key))


def cached_json(key, url, ttl):
    path = _cache_path(key + ".json")
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < ttl:
        with open(path) as f:
            return json.load(f)
    try:
        data = json.loads(fetch(url))
    except Exception:
        if os.path.exists(path):  # stale is better than nothing
            with open(path) as f:
                return json.load(f)
        raise
    with open(path, "w") as f:
        json.dump(data, f)
    return data


def download_image(url, name, ttl=900):
    path = _cache_path(name)
    if not (os.path.exists(path) and time.time() - os.path.getmtime(path) < ttl):
        data = fetch(url, timeout=25, binary=True)
        with open(path, "wb") as f:
            f.write(data)
    return path


def sun_image():
    """Live Sun picture with fallbacks (SDO sometimes resets connections)."""
    last = None
    for url in ("https://sdo.gsfc.nasa.gov/assets/img/latest/latest_1024_HMIIF.jpg",
                "https://sdo.gsfc.nasa.gov/assets/img/latest/latest_512_HMIIF.jpg",
                "https://sdo.gsfc.nasa.gov/assets/img/latest/latest_1024_0193.jpg",
                "https://soho.nascom.nasa.gov/data/realtime/hmi_igr/1024/latest.jpg",
                "https://soho.nascom.nasa.gov/data/realtime/eit_304/1024/latest.jpg"):
        try:
            return download_image(url, "main_sun.jpg", 1800)
        except Exception as e:
            last = e
    raise last


def nasa_key(default="DEMO_KEY"):
    for p in ("/etc/apod_api_key", "/etc/enigma2/apod/api_key"):
        try:
            with open(p) as f:
                k = f.read().strip()
                if k:
                    return k
        except Exception:
            pass
    return default


# ------------------------------------------------------------ observing weather
def sky_conditions(lat, lon):
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%.4f&longitude=%.4f"
           "&hourly=cloud_cover,cloud_cover_low,cloud_cover_mid,cloud_cover_high,"
           "relative_humidity_2m,visibility,temperature_2m&timezone=auto&forecast_days=4"
           % (lat, lon))
    data = cached_json("meteo4_%.2f_%.2f" % (lat, lon), url, 3600)
    h = data.get("hourly", {})
    rows = []
    for i, t in enumerate(h.get("time", [])):
        try:
            ts = time.mktime(time.strptime(t, "%Y-%m-%dT%H:%M"))
        except Exception:
            continue
        rows.append({"ts": ts,
                     "cloud": h["cloud_cover"][i],
                     "low": h["cloud_cover_low"][i],
                     "mid": h["cloud_cover_mid"][i],
                     "high": h["cloud_cover_high"][i],
                     "hum": h["relative_humidity_2m"][i],
                     "vis": h["visibility"][i],
                     "temp": h["temperature_2m"][i]})
    return rows


def night_clouds(rows, t_from, t_to):
    sel = [r for r in rows if t_from <= r["ts"] <= t_to and r["cloud"] is not None]
    if not sel:
        return None
    return {"avg": sum(r["cloud"] for r in sel) / len(sel),
            "min": min(r["cloud"] for r in sel),
            "temp": sum(r["temp"] for r in sel) / len(sel),
            "hum": sum(r["hum"] for r in sel) / len(sel),
            "hours": sel}


def seeing_7timer(lat, lon):
    url = ("https://www.7timer.info/bin/astro.php?lon=%.3f&lat=%.3f&ac=0&unit=metric"
           "&output=json&tzshift=0" % (lon, lat))
    data = cached_json("7timer_%.2f_%.2f" % (lat, lon), url, 3 * 3600)
    init = data.get("init", "")
    t0 = calendar.timegm(time.strptime(init, "%Y%m%d%H"))
    out = []
    for r in data.get("dataseries", []):
        out.append({"ts": t0 + r["timepoint"] * 3600, "seeing": r.get("seeing"),
                    "transparency": r.get("transparency"), "cloud": r.get("cloudcover")})
    return out


# ------------------------------------------------------------ space weather
def _rows(data):
    """SWPC products come as [header,row...] or as list of dicts."""
    if isinstance(data, list) and data and isinstance(data[0], list):
        head = data[0]
        return [dict(zip(head, r)) for r in data[1:]]
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return [data]
    return []


def space_weather():
    res = {}
    try:
        kp = _rows(cached_json("kp", "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json", 900))
        res["kp"] = [(r.get("time_tag"), float(r.get("Kp", r.get("kp_index", 0)) or 0)) for r in kp][-8:]
    except Exception as e:
        res["kp_err"] = str(e)
    try:
        fc = cached_json("kpf", "https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json", 3600)
        rows = _rows(fc)
        now = time.strftime("%Y-%m-%d %H", time.gmtime())
        res["kp_fc"] = [(r.get("time_tag"), float(r.get("kp", r.get("Kp", 0)) or 0))
                        for r in rows if str(r.get("time_tag", ""))[:13].replace("T", " ") >= now][:8]
    except Exception as e:
        res["kpf_err"] = str(e)
    try:
        fl = cached_json("flares", "https://services.swpc.noaa.gov/json/goes/primary/xray-flares-7-day.json", 1800)
        res["flares"] = [(f.get("max_time") or f.get("begin_time"), f.get("max_class"))
                         for f in fl if f.get("max_class")][-10:]
    except Exception as e:
        res["fl_err"] = str(e)
    for key, url in (("wind", "https://services.swpc.noaa.gov/products/summary/solar-wind-speed.json"),
                     ("mag", "https://services.swpc.noaa.gov/products/summary/solar-wind-mag-field.json"),
                     ("f107", "https://services.swpc.noaa.gov/products/summary/10cm-flux.json")):
        try:
            rows = _rows(cached_json(key, url, 900))
            res[key] = rows[-1] if rows else {}
        except Exception as e:
            res[key + "_err"] = str(e)
    return res


def kp_label(kp):
    if kp >= 7:
        return "Severe storm (G3+): aurora possible in Italy"
    if kp >= 6:
        return "Strong storm (G2): aurora possible in N. Italy"
    if kp >= 5:
        return "Minor storm (G1)"
    if kp >= 4:
        return "Active"
    return "Quiet"


def near_earth_objects(days=3):
    t0 = time.strftime("%Y-%m-%d")
    t1 = time.strftime("%Y-%m-%d", time.localtime(time.time() + (days - 1) * 86400))
    url = ("https://api.nasa.gov/neo/rest/v1/feed?start_date=%s&end_date=%s&api_key=%s"
           % (t0, t1, nasa_key()))
    data = cached_json("neo_" + t0, url, 6 * 3600)
    out = []
    for day, items in data.get("near_earth_objects", {}).items():
        for o in items:
            ca = (o.get("close_approach_data") or [{}])[0]
            out.append({
                "name": o.get("name", "").strip("()"),
                "date": ca.get("close_approach_date_full") or day,
                "ld": float(ca.get("miss_distance", {}).get("lunar", 0)),
                "km": float(ca.get("miss_distance", {}).get("kilometers", 0)),
                "speed": float(ca.get("relative_velocity", {}).get("kilometers_per_hour", 0)),
                "size": o.get("estimated_diameter", {}).get("meters", {}).get("estimated_diameter_max", 0),
                "hazard": o.get("is_potentially_hazardous_asteroid", False),
            })
    out.sort(key=lambda x: x["ld"])
    return out


def upcoming_launches(n=15):
    url = "https://ll.thespacedevs.com/2.2.0/launch/upcoming/?limit=%d&mode=list" % n
    data = cached_json("launches", url, 3 * 3600)
    out = []
    for r in data.get("results", []):
        out.append({"title": r.get("name", ""), "date": r.get("net", ""),
                    "text": "%s\n%s\n%s" % (r.get("lsp_name") or "", r.get("location") or "",
                                            r.get("status", {}).get("name", "") if isinstance(r.get("status"), dict) else ""),
                    "link": r.get("url", "")})
    return out


# ------------------------------------------------------------ news
_TAG = re.compile(r"<[^>]+>")


def clean_html(s):
    s = _TAG.sub("", s or "")
    for a, b in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'),
                 ("&#8217;", "'"), ("&#8216;", "'"), ("&#8220;", '"'), ("&#8221;", '"'),
                 ("&#8211;", "-"), ("&#8212;", "-"), ("&nbsp;", " "), ("&#039;", "'"),
                 ("&#8230;", "..."), ("&hellip;", "...")):
        s = s.replace(a, b)
    return re.sub(r"\s+\n", "\n", re.sub(r"[ \t]+", " ", s)).strip()


def _html_list(url):
    """Generic article list from an HTML news page (no RSS)."""
    from_ = re.match(r"(https?://[^/]+)(/.*)", url)
    host, path = from_.group(1), from_.group(2).rstrip("/")
    html = fetch(url)
    items, seen = [], set()
    pat = re.compile(r'<a[^>]+href="((?:%s)?%s/[a-z0-9][^"#?]+)"[^>]*>(.*?)</a>' % (re.escape(host), re.escape(path)), re.S | re.I)
    for href, inner in pat.findall(html):
        full = href if href.startswith("http") else host + href
        title = clean_html(inner)
        if full in seen or len(title) < 15:
            continue
        seen.add(full)
        items.append({"title": title.split("\n")[0][:160], "date": "", "text": "", "link": full, "image": ""})
    return items


def article(url):
    """Text and main image of a web article (used when the feed has no body)."""
    html = fetch(url)
    m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', html)
    img = m.group(1) if m else ""
    body = re.sub(r"(?is)<(script|style|nav|header|footer)[^>]*>.*?</\1>", "", html)
    paras = [clean_html(p) for p in re.findall(r"(?is)<(?:p|h2|h3|li)[^>]*>(.*?)</(?:p|h2|h3|li)>", body)]
    paras = [p for p in paras if len(p) > 40]
    return "\n\n".join(paras[:60]), img


def news(feed_index):
    name, url = NEWS_FEEDS[feed_index % len(NEWS_FEEDS)]
    if url.startswith("html:"):
        return name, _html_list(url[5:])
    path = _cache_path("rss_%d.xml" % feed_index)
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < 1800:
        with open(path, "rb") as f:
            raw = f.read()
    else:
        raw = fetch(url, binary=True)
        with open(path, "wb") as f:
            f.write(raw)
    root = ET.fromstring(raw)
    items = []
    ns_content = "{http://purl.org/rss/1.0/modules/content/}encoded"
    for it in root.iter("item"):
        desc = it.findtext(ns_content) or it.findtext("description") or ""
        img = ""
        for child in it:
            if child.tag.endswith("content") or child.tag.endswith("thumbnail") or child.tag == "enclosure":
                u = child.attrib.get("url", "")
                if u and re.search(r"\.(jpe?g|png)", u, re.I):
                    img = u
                    break
        if not img:
            m = re.search(r'<img[^>]+src="([^"]+\.(?:jpe?g|png)[^"]*)"', desc, re.I)
            img = m.group(1) if m else ""
        items.append({"title": clean_html(it.findtext("title")),
                      "date": (it.findtext("pubDate") or "")[:22],
                      "date_raw": it.findtext("pubDate") or "",
                      "text": clean_html(desc), "link": it.findtext("link") or "",
                      "image": img})
    if not items:  # Atom
        a = "{http://www.w3.org/2005/Atom}"
        for e in root.iter(a + "entry"):
            link = e.find(a + "link")
            items.append({"title": clean_html(e.findtext(a + "title")),
                          "date": (e.findtext(a + "updated") or "")[:16],
                          "date_raw": e.findtext(a + "updated") or e.findtext(a + "published") or "",
                          "text": clean_html(e.findtext(a + "summary") or e.findtext(a + "content")),
                          "link": link.attrib.get("href", "") if link is not None else "",
                          "image": ""})
    return name, items


def geocode(name):
    url = ("https://geocoding-api.open-meteo.com/v1/search?name=%s&count=10&language=en&format=json"
           % quote(name))
    data = json.loads(fetch(url))
    out = []
    for r in data.get("results", []) or []:
        label = ", ".join(x for x in (r.get("name"), r.get("admin1"), r.get("country")) if x)
        out.append((label, r.get("name"), r.get("latitude"), r.get("longitude")))
    return out


def ip_locate():
    """Approximate position from the public IP (city level)."""
    try:
        d = json.loads(fetch("https://ipwho.is/", timeout=10))
        if d.get("success"):
            return d.get("city"), float(d["latitude"]), float(d["longitude"]), d.get("country", "")
    except Exception as e:
        print("[AstroSky] ipwho.is", e)
    d = json.loads(fetch("http://ip-api.com/json/", timeout=10))
    if d.get("status") == "success":
        return d.get("city"), float(d["lat"]), float(d["lon"]), d.get("country", "")
    raise ValueError("geolocation failed")


def aurora(lat, lon):
    """Aurora probability at the observer's place (NOAA SWPC OVATION, about 30 minutes ahead)."""
    from . import forecast as F
    data = cached_json("ovation", "https://services.swpc.noaa.gov/json/ovation_aurora_latest.json", 1200)
    return F.aurora_local(data, lat, lon)


def kp_now():
    try:
        kp = _rows(cached_json("kp", "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json", 900))
        r = kp[-1]
        return float(r.get("Kp", r.get("kp_index", 0)) or 0)
    except Exception:
        return None



def _date_ts(s):
    try:
        from email.utils import parsedate_tz, mktime_tz
        t = parsedate_tz(s)
        if t:
            return mktime_tz(t)
    except Exception:
        pass
    try:
        return calendar.timegm(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S"))
    except Exception:
        return 0


def news_all(limit=120):
    """Latest items from every RSS feed, newest first."""
    from threading import Thread
    res = []

    def one(i):
        try:
            name, items = news(i)
            for it in items[:25]:
                it = dict(it)
                it["ts"] = _date_ts(it.get("date_raw") or it.get("date", ""))
                it["source"] = name
                res.append(it)
        except Exception as e:
            print("[AstroSky] feed", i, e)
    th = [Thread(target=one, args=(i,)) for i, (n, u) in enumerate(NEWS_FEEDS) if not u.startswith("html:")]
    for t in th:
        t.start()
    for t in th:
        t.join(30)
    res.sort(key=lambda x: x["ts"], reverse=True)
    for it in res:
        if it["ts"]:
            it["date"] = "%s  %s" % (time.strftime("%d/%m %H:%M", time.localtime(it["ts"])), it["source"])
        else:
            it["date"] = it["source"]
    return _("All sources"), res[:limit]


def _(t):
    return t



def nasa_images(query, n=10):
    """Photos from the NASA Image and Video Library (no key needed)."""
    url = ("https://images-api.nasa.gov/search?q=%s&media_type=image&page_size=%d"
           % (quote(query), n))
    data = cached_json("nasaimg_" + re.sub(r"\W+", "_", query.lower()), url, 7 * 86400)
    out = []
    for it in data.get("collection", {}).get("items", [])[:n]:
        links = it.get("links") or []
        meta = (it.get("data") or [{}])[0]
        if not links:
            continue
        href = links[0].get("href", "")
        out.append({"thumb": href, "medium": href.replace("~thumb", "~medium"),
                    "title": meta.get("title", ""), "text": clean_html(meta.get("description", ""))[:600],
                    "date": (meta.get("date_created") or "")[:10], "id": meta.get("nasa_id", "")})
    return out


SMALL_BODIES = ("1 Ceres", "4 Vesta", "2 Pallas", "3 Juno", "433 Eros")


def small_body(name):
    """Osculating elements from JPL SBDB (cached 30 days)."""
    url = "https://ssd-api.jpl.nasa.gov/sbdb.api?phys-par=1&sstr=%s" % quote(name.split(" ", 1)[0])
    data = cached_json("sbdb_" + re.sub(r"\W+", "_", name), url, 30 * 86400)
    orb = data.get("orbit", {})
    el = dict((e.get("name"), e.get("value")) for e in orb.get("elements", []))
    return {"name": data.get("object", {}).get("shortname") or name,
            "epoch": float(orb.get("epoch")), "e": float(el["e"]), "a": float(el["a"]),
            "i": float(el["i"]), "om": float(el["om"]), "w": float(el["w"]), "ma": float(el["ma"]),
            "H": float((data.get("phys_par") and [p.get("value") for p in data["phys_par"] if p.get("name") == "H"] or [10])[0] or 10)}


def small_bodies():
    out = []
    for n in SMALL_BODIES:
        try:
            out.append(small_body(n))
        except Exception as e:
            _log("sbdb %s : %r" % (n, e))
    return out


_TLE_FAIL = {}


def tle(catnr):
    """Two-line elements (cached 12 h). If CelesTrak does not answer, the last copy is used and
    the server is not asked again for 30 minutes; the ISS also has the ARISS mirror."""
    path = _cache_path("tle_%d.txt" % catnr)
    fresh = os.path.exists(path) and time.time() - os.path.getmtime(path) < 12 * 3600
    txt = None
    if not fresh and time.time() - _TLE_FAIL.get(catnr, 0) > 1800:
        urls = ["https://celestrak.org/NORAD/elements/gp.php?CATNR=%d&FORMAT=tle" % catnr]
        if catnr == 25544:
            urls.append("https://live.ariss.org/iss.txt")
        for u in urls:
            try:
                txt = fetch(u, timeout=8)
                if "1 " in txt and "2 " in txt:
                    with open(path, "w") as f:
                        f.write(txt)
                    break
                txt = None
            except Exception:
                txt = None
        if txt is None:
            _TLE_FAIL[catnr] = time.time()
    if txt is None:
        if not os.path.exists(path):
            raise IOError("no orbital data for %d (CelesTrak not reachable)" % catnr)
        with open(path) as f:
            txt = f.read()
    lines = [x.strip() for x in txt.splitlines() if x.strip()]
    l1 = [x for x in lines if x.startswith("1 ")][0]
    l2 = [x for x in lines if x.startswith("2 ")][0]
    return l1, l2


def translate(text, target="it"):
    """Google Translate (free 'gtx' endpoint), split in chunks of ~1500 characters."""
    out = []
    chunk = ""
    parts = text.split("\n")
    chunks = []
    for p in parts:
        if len(chunk) + len(p) > 1500:
            chunks.append(chunk)
            chunk = ""
        chunk += p + "\n"
    if chunk.strip():
        chunks.append(chunk)
    for c in chunks:
        url = ("https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=%s&dt=t&q=%s"
               % (target, quote(c)))
        data = json.loads(fetch(url, timeout=20))
        out.append("".join(seg[0] for seg in data[0] if seg and seg[0]))
    return "".join(out).strip()


def comet_elements():
    """MPC orbital elements of all comets (refreshed once a day)."""
    path = _cache_path("comets_mpc.txt")
    if not (os.path.exists(path) and time.time() - os.path.getmtime(path) < 86400):
        try:
            txt = fetch("https://www.minorplanetcenter.net/iau/Ephemerides/Comets/Soft00Cmt.txt", timeout=25)
            with open(path, "w") as f:
                f.write(txt)
        except Exception:
            if not os.path.exists(path):
                raise
    with open(path) as f:
        return f.read()


def light_pollution(lat, lon):
    """Artificial sky brightness (mcd/m², World Atlas 2015) from lightpollutionmap.info."""
    path = _cache_path("lp_%.3f_%.3f.json" % (lat, lon))
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    txt = fetch("https://www.lightpollutionmap.info/QueryRaster/?ql=wa_2015&qt=point&qd=%.5f,%.5f" % (lon, lat),
                timeout=15).strip()
    val = float(txt.split(",")[0])
    with open(path, "w") as f:
        json.dump(val, f)
    return val


# ------------------------------------------------------------ launches, history, gallery
def launches_detailed(n=15):
    url = "https://ll.thespacedevs.com/2.2.0/launch/upcoming/?limit=%d" % n
    data = cached_json("launches_det", url, 3 * 3600)
    out = []
    for r in data.get("results", []):
        def g(*path):
            v = r
            for p in path:
                v = v.get(p) if isinstance(v, dict) else None
            return v or ""
        try:
            net = calendar.timegm(time.strptime(r.get("net", "")[:19], "%Y-%m-%dT%H:%M:%S"))
        except Exception:
            net = 0
        vids = r.get("vidURLs") or []
        out.append({"name": r.get("name", ""), "net": net, "status": g("status", "name"),
                    "provider": g("launch_service_provider", "name"), "rocket": g("rocket", "configuration", "full_name"),
                    "mission": g("mission", "description"), "orbit": g("mission", "orbit", "name"),
                    "pad": g("pad", "name"), "location": g("pad", "location", "name"), "image": r.get("image") or "",
                    "video": (vids[0].get("url") if vids and isinstance(vids[0], dict) else "")})
    return out


SPACE_WORDS = ("spazi", "space", "satellit", "astronaut", "cosmonaut", "luna", "lunar", "moon", "nasa", "esa ", "apollo",
               "sputnik", "razzo", "rocket", "lanci", "launch", "orbit", "pianet", "planet", "comet", "telescop", "marte",
               "mars", "giove", "jupiter", "saturn", "venere", "venus", "mercurio", "mercury", "stazione spaziale",
               "space station", "shuttle", "voyager", "hubble", "gagarin", "soyuz", "sonda", "probe", "asteroid",
               "galass", "galax", "eclissi", "eclipse", "supernova", "astronom")


def space_history(lang="it"):
    lt = time.localtime()
    url = "https://api.wikimedia.org/feed/v1/wikipedia/%s/onthisday/events/%02d/%02d" % (lang, lt.tm_mon, lt.tm_mday)
    data = cached_json("onthisday_%s_%02d%02d" % (lang, lt.tm_mon, lt.tm_mday), url, 86400)
    out = []
    for e in data.get("events", []):
        txt = e.get("text", "")
        if any(w in txt.lower() for w in SPACE_WORDS):
            out.append((e.get("year", 0), txt))
    out.sort(key=lambda x: -x[0])
    return out


GALLERIES = (
    ("ESA/Hubble - picture of the week", "rss", "https://feeds.feedburner.com/hubble_potw/"),
    ("ESA/Webb - picture of the month", "rss", "https://feeds.feedburner.com/esawebb/potm"),
    ("ESA/Webb - latest images", "rss", "https://feeds.feedburner.com/esawebb/images/"),
    ("ESO - picture of the week", "rss", "https://feeds.feedburner.com/eso_potw"),
    ("NASA - image of the day", "rss", "https://www.nasa.gov/feeds/iotd-feed/"),
    ("Mars - Perseverance (raw)", "mars", "mars2020"),
    ("Mars - Curiosity (raw)", "mars", "msl"),
)


def _fix_url(u):
    u = (u or "").strip()
    k = u.rfind("http")
    return u[k:] if k > 0 else u


def gallery(index):
    name, kind, src = GALLERIES[index % len(GALLERIES)]
    items = []
    if kind == "rss":
        raw = fetch(src, binary=True)
        root = ET.fromstring(raw)
        for it in root.iter("item"):
            img = ""
            enc = it.find("enclosure")
            if enc is not None and enc.attrib.get("url"):
                img = enc.attrib["url"]
            desc = it.findtext("description") or ""
            if not img:
                for child in it:
                    if child.tag.endswith("content") or child.tag.endswith("thumbnail"):
                        img = child.attrib.get("url", "")
                        if img:
                            break
            if not img:
                m = re.search(r'<img[^>]+src="([^"]+)"', desc, re.I)
                img = m.group(1) if m else ""
            if img:
                items.append({"title": clean_html(it.findtext("title")), "image": _fix_url(img),
                              "text": clean_html(desc)[:900], "date": (it.findtext("pubDate") or "")[:16]})
    else:
        url = ("https://mars.nasa.gov/rss/api/?feed=raw_images&category=%s&feedtype=json&num=30&page=0&order=sol+desc"
               % src)
        data = json.loads(fetch(url, timeout=20))
        for im in data.get("images") or data.get("items") or []:
            files = im.get("image_files") or {}
            img = files.get("medium") or files.get("large") or files.get("small") or im.get("https_url") or im.get("url")
            cam = im.get("camera")
            cam = cam.get("instrument") if isinstance(cam, dict) else (im.get("instrument") or "")
            if img:
                items.append({"title": "Sol %s - %s" % (im.get("sol", "?"), cam), "image": img,
                              "text": im.get("title") or "", "date": (im.get("date_taken_utc") or im.get("date_taken") or "")[:16]})
    return name, items[:40]


# ------------------------------------------------------------ more satellites (CelesTrak)
def _parse_tle(txt):
    lines = [x.rstrip() for x in txt.splitlines() if x.strip()]
    out = []
    for i in range(len(lines) - 2):
        if lines[i + 1].startswith("1 ") and lines[i + 2].startswith("2 ") and not lines[i].startswith(("1 ", "2 ")):
            out.append((lines[i].strip(), lines[i + 1].strip(), lines[i + 2].strip()))
    return out


def tle_group(group, ttl=6 * 3600):
    """All the satellites of a CelesTrak group: [(name, line1, line2)] (cached)."""
    path = _cache_path("tleg_%s.txt" % group)
    if not (os.path.exists(path) and time.time() - os.path.getmtime(path) < ttl):
        try:
            txt = fetch("https://celestrak.org/NORAD/elements/gp.php?GROUP=%s&FORMAT=tle" % group, timeout=20)
            if "1 " in txt:
                with open(path, "w") as f:
                    f.write(txt)
        except Exception as e:
            _log("tle group %s: %r" % (group, e))
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return _parse_tle(f.read())


def sat_search(query):
    """Satellites by NORAD number or by (part of the) name: [(name, catnr)]."""
    q = query.strip()
    if q.isdigit():
        url = "https://celestrak.org/NORAD/elements/gp.php?CATNR=%d&FORMAT=tle" % int(q)
    else:
        url = "https://celestrak.org/NORAD/elements/gp.php?NAME=%s&FORMAT=tle" % quote(q)
    res = []
    for name, l1, l2 in _parse_tle(fetch(url, timeout=15))[:40]:
        try:
            res.append((name, int(l1[2:7])))
        except ValueError:
            pass
    return res


def starlink_trains():
    """Starlink satellites launched in the last days, still in a 'train' at low altitude:
    one representative per launch [(name, line1, line2, count)]."""
    groups = {}
    for name, l1, l2 in tle_group("last-30-days"):
        if not name.upper().startswith("STARLINK"):
            continue
        launch = l1[9:14].strip()  # international designator: year + launch number
        try:
            mm = float(l2[52:63])
        except ValueError:
            continue
        groups.setdefault(launch, []).append((mm, name, l1, l2))
    out = []
    for launch, sats in sorted(groups.items()):
        sats.sort()
        mm, name, l1, l2 = sats[len(sats) // 2]
        if mm > 15.3:  # below about 450 km: still raising the orbit, the satellites fly in a line
            out.append(("Starlink 20%s-%s" % (launch[:2], launch[2:]), l1, l2, len(sats)))
    return out


# ------------------------------------------------------------ supernovae and novae
def cached_text(key, urls, ttl):
    path = _cache_path(key + ".txt")
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < ttl:
        with open(path) as f:
            return f.read()
    for u in urls:
        try:
            txt = fetch(u, timeout=25)
            if txt and len(txt) > 500:
                with open(path, "w") as f:
                    f.write(txt)
                return txt
        except Exception as e:
            _log("%s: %r" % (u, e))
    if os.path.exists(path):
        with open(path) as f:
            return f.read()
    raise IOError("not reachable: %s" % urls[0])


def transients():
    """Bright supernovae and recent galactic novae (cached 6 hours)."""
    from . import transients as T
    out = []
    try:
        sn = T.parse_supernovae(cached_text("snactive", T.SN_URLS, 6 * 3600))
        _log("supernovae: %d brighter than mag 16" % len(sn))
        out += sn
    except Exception as e:
        _log("supernovae: %r" % e)
    try:
        nv = T.parse_novae(cached_text("novae", (T.NOVA_URL,), 6 * 3600))
        _log("novae: %d in the last 120 days" % len(nv))
        out += nv
    except Exception as e:
        _log("novae: %r" % e)
    return out

