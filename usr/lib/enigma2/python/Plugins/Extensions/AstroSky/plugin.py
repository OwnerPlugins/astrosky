#!/usr/bin/python
# -*- coding: utf-8 -*-
"""
AstroSky - astronomy for Enigma2 (OpenPLi / OpenATV, Python 3)
Tonight's sky, planets, Moon, events, meteor showers, space weather,
live Sun images and astronomy news.
"""
from __future__ import absolute_import, division

import math
import os
import re
import time

from enigma import ePicLoad, ePoint, eTimer, eListboxPythonMultiContent, gFont, gRGB, \
    RT_HALIGN_LEFT, RT_HALIGN_RIGHT, RT_VALIGN_CENTER
from twisted.internet.threads import deferToThread, deferToThreadPool
from twisted.internet import reactor
from twisted.python.threadpool import ThreadPool

from Components.ActionMap import ActionMap
from Components.Language import language
from Components.ConfigList import ConfigListScreen
from Components.Label import Label
from Components.MenuList import MenuList
from Components.MultiContent import MultiContentEntryText, MultiContentEntryPixmapAlphaBlend
from Components.Pixmap import Pixmap
from Components.ScrollLabel import ScrollLabel
from Components.config import config, configfile, getConfigListEntry, \
    ConfigSubsection, ConfigText, ConfigSelection, ConfigYesNo, ConfigInteger
from Plugins.Plugin import PluginDescriptor
from Screens.ChoiceBox import ChoiceBox
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Screens.VirtualKeyBoard import VirtualKeyBoard

from . import _, load_skin, sc, PLUGIN_PATH, SCALE as SCALE_F, log, LOG_FILE
from . import astro_calc as A
from .stars import STARS
from . import events as EV
from . import sources as S

# ---------------------------------------------------------------- config
config.plugins.AstroSky = ConfigSubsection()
cfg = config.plugins.AstroSky
cfg.city = ConfigText(default="Rome", fixed_size=False)
cfg.latitude = ConfigText(default="41.9028", fixed_size=False)
cfg.longitude = ConfigText(default="12.4964", fixed_size=False)
cfg.min_alt = ConfigSelection(default="10", choices=[(str(x), "%d°" % x) for x in (0, 5, 10, 15, 20, 30)])
cfg.event_days = ConfigSelection(default="60", choices=[("30", "30"), ("60", "60"), ("90", "90"), ("180", "180")])
cfg.feed = ConfigSelection(default="all", choices=[("all", _("All sources"))] + [(str(i), n) for i, (n, u) in enumerate(S.NEWS_FEEDS)])
cfg.use_7timer = ConfigYesNo(default=True)
cfg.ext_menu = ConfigYesNo(default=True)
cfg.update_check = ConfigYesNo(default=True)
cfg.located = ConfigYesNo(default=False)
cfg.const_lines = ConfigYesNo(default=True)
cfg.star_mag = ConfigSelection(default="5.0", choices=[("0", _("only the brightest")), ("4.0", "4.0"), ("4.5", "4.5"),
                                                          ("5.0", "5.0"), ("5.5", "5.5")])
N_CONST_LABELS = 24
cfg.alerts = ConfigYesNo(default=True)
cfg.auto_translate = ConfigYesNo(default=False)
cfg.bortle = ConfigSelection(default="auto", choices=[("auto", _("automatic (light-pollution atlas)"))] +
                             [(str(b), "Bortle %d" % b) for b in range(1, 10)])
cfg.bortle_detected = ConfigInteger(default=0, limits=(0, 9))
cfg.instrument = ConfigSelection(default="binoculars", choices=[("eye", _("naked eye")), ("binoculars", _("binoculars")),
                                                                ("telescope", _("telescope"))])
cfg.aperture = ConfigInteger(default=114, limits=(20, 1000))
cfg.focal = ConfigInteger(default=900, limits=(100, 6000))
cfg.eyepieces = ConfigText(default="25,10,6", fixed_size=False)
cfg.afov = ConfigSelection(default="52", choices=[(x, x + "°") for x in ("40", "45", "52", "60", "68", "72", "82", "100")])
cfg.binocular = ConfigText(default="10x50", fixed_size=False)
cfg.solar_live = ConfigSelection(default="1", choices=[("0", _("off")), ("1", _("every second"))] + [(str(x), _("every %d seconds") % x) for x in (2, 5, 10, 20, 30, 60, 120, 300)])
cfg.alert_iss = ConfigYesNo(default=True)
cfg.alert_min = ConfigSelection(default="10", choices=[("5", "5"), ("10", "10"), ("15", "15"), ("30", "30")])
cfg.alert_kp = ConfigYesNo(default=True)
cfg.alert_aurora = ConfigYesNo(default=True)
cfg.sat_extra = ConfigText(default="", fixed_size=False)  # "catnr:name;catnr:name"
cfg.sat_starlink = ConfigYesNo(default=True)
cfg.alert_trans = ConfigYesNo(default=True)
cfg.remind_min = ConfigSelection(default="15", choices=[(str(x), _("%d minutes before") % x) for x in (5, 10, 15, 30, 60)])
cfg.alert_events = ConfigYesNo(default=True)
cfg.alert_hour = ConfigSelection(default="20", choices=[(str(h), "%02d:00" % h) for h in range(17, 24)])

# strings built at runtime, listed here for xgettext
_DYN = (_("New Moon"), _("Waxing Crescent"), _("First Quarter"), _("Waxing Gibbous"),
        _("Full Moon"), _("Waning Gibbous"), _("Last Quarter"), _("Waning Crescent"),
        _("N"), _("NE"), _("E"), _("SE"), _("S"), _("SW"), _("W"), _("NW"),
        _("All"), _("Moon phases"), _("Planets"), _("Meteor showers"), _("Eclipses & seasons"),
        _("Quiet"), _("Active"), _("Minor storm (G1)"), _("Strong storm (G2): aurora possible in N. Italy"),
        _("Severe storm (G3+): aurora possible in Italy"),
        # events.py
        _("%s peak"), _("%s - %s conjunction"), _("%s at opposition"), _("%s greatest elongation"),
        _("%s (somewhere on Earth)"), _("Solar eclipse"), _("Lunar eclipse"),
        _("March equinox"), _("June solstice"), _("September equinox"), _("December solstice"),
        _("Moon latitude %.2f deg at syzygy"), _("Mag %.1f - best of the year"),
        _("%.1f deg, %s sky"), _("evening (E)"), _("morning (W)"), _("Separation %.1f deg"),
        _("ZHR %d, Moon %d%%, conditions %s. Parent: %s. Active %02d/%02d - %02d/%02d"),
        _("excellent"), _("fair"), _("poor (moonlight)"),
        _("Quadrantids"), _("Lyrids"), _("Eta Aquariids"), _("Southern Delta Aquariids"), _("Perseids"),
        _("Draconids"), _("Orionids"), _("Southern Taurids"), _("Northern Taurids"), _("Leonids"),
        _("Geminids"), _("Ursids"),
        _("Gamma Normids"), _("Eta Lyrids"), _("June Bootids"), _("Alpha Capricornids"), _("Kappa Cygnids"),
        _("Alpha Aurigids"), _("September Epsilon Perseids"), _("October Camelopardalids"),
        _("Alpha Monocerotids"), _("Puppid-Velids"), _("Monocerotids"), _("Sigma Hydrids"), _("Coma Berenicids"),
        _("Moon at perigee"), _("Moon at apogee"), _("%d km from Earth"), _("%s at quadrature"),
        _("90 deg %s of the Sun"), _("east (evening)"), _("west (morning)"),
        _("Pleiades (M45)"), _("Beehive Cluster (M44)"), _("Lagoon Nebula (M8)"),
        _("Sky dome"), _("Horizon view"), _("Earth globe"),
        _("Whole system (log scale)"), _("Up to Jupiter"), _("Inner planets and asteroid belt"),
        _("Earth neighbourhood"), _("Earth-Moon system"), _("The whole Earth"),
        _("Amas de l'Ecu de Sobieski"), _("Andromeda"), _("Andromeda Galaxy"), _("Aquarius"), _("Auriga"),
        _("Barbell Nebula"), _("Beehive Cluster"), _("Black Eye Galaxy"), _("Bode's Galaxy"),
        _("Butterfly Cluster"), _("Cancer"), _("Canes Venatici"), _("Canis Major"), _("Capricornus"),
        _("Cassiopeia"), _("Cetus"), _("Checkmark Nebula"), _("Cigar Galaxy"), _("Coma Berenices"),
        _("Coma Pinwheel"), _("Crab Nebula"), _("Cygnus"), _("Draco"), _("Dumbbell Nebula"),
        _("Eagle Nebula"), _("Gemini"), _("Hercules"), _("Hercules Globular Cluster"), _("Hydra"),
        _("Lagoon Nebula"), _("Leo"), _("Lepus"), _("Lyra"), _("Mairan's Nebula"), _("Monoceros"),
        _("Ophiuchus"), _("Orion"), _("Orion Nebula"), _("Owl Nebula"), _("Pegasus"), _("Perseus"),
        _("Pinwheel Galaxy"), _("Pisces"), _("Pleiades"), _("Ptolemy's Cluster"), _("Puppis"),
        _("Ring Nebula"), _("Sagitta"), _("Sagittarius"), _("Scorpius"), _("Scutum"), _("Serpens"),
        _("Small Sgr Star Cloud"), _("Sombrero Galaxy"), _("Southern Pinwheel Galaxy"), _("Spindle Galaxy"),
        _("Sunflower Galaxy"), _("Taurus"), _("Triangulum"), _("Triangulum Galaxy"), _("Trifid Nebula"),
        _("Ursa Major"), _("Virgo"), _("Virgo Galaxy"), _("Vulpecula"), _("Whirlpool Galaxy"),
        _("Winnecke 4"),
        _("total"), _("partial"), _("annular"), _("penumbral"),
        _("Excellent dark site"), _("Truly dark site"), _("Rural sky"), _("Rural/suburban transition"), _("Suburban sky"),
        _("Bright suburban sky"), _("Suburban/urban transition"), _("City sky"), _("Inner-city sky"),
        _("Mare Imbrium"), _("Mare Serenitatis"), _("Mare Tranquillitatis"), _("Mare Crisium"), _("Mare Fecunditatis"),
        _("Mare Nectaris"), _("Mare Nubium"), _("Oceanus Procellarum"), _("Mare Frigoris"), _("Mare Humorum"),
        _("Mare Vaporum"), _("Apollo 11"), _("Apollo 15"), _("Apollo 17"), _("Moon occults %s"),
        _("From %s to %s, Moon %d° high%s"), _(" (not visible)"),
        _("naked eye"), _("binoculars"), _("small telescope"), _("telescope 150 mm+"),
        _("Galaxy"), _("Globular cluster"), _("Open cluster"), _("Planetary nebula"), _("Nebula"), _("Emission nebula"),
        _("Star cluster with nebula"), _("Supernova remnant"), _("Reflection nebula"), _("Star cloud"), _("Double star"),
        _("Asterism"), _("Naked eye and binoculars"), _("Galaxies"), _("Star clusters"), _("Nebulae"),
        _("Inner Oort cloud and Sedna"), _("Heliopause and Voyager probes"), _("Kuiper belt and dwarf planets"),
        _("Up to Pluto"), _("Whole planetary system"), _("Inner planets"), _("Close-up"),
        _("Orion"), _("Ursa Major"), _("Cassiopeia"), _("Cygnus"), _("Lyra"), _("Leo"), _("Scorpius"),
        _("Gemini"), _("Taurus"), _("Canis Major"), _("Pegasus"), _("Bootes"), _("Aquila"), _("Ursa Minor"), _("Auriga"),
        _("Aldebaran"), _("Regulus"), _("Spica"), _("Antares"), _("Pollux"), _("Elnath"))

COL_OK = 0x66dd88
COL_DIM = 0x8a94b0
COL_FG = 0xe8ecf5
COL_ACC = 0xffcc66
COL_WARN = 0xff7755


def lat_lon():
    try:
        return float(cfg.latitude.value), float(cfg.longitude.value)
    except ValueError:
        return 41.9028, 12.4964


def hm(ts):
    return time.strftime("%H:%M", A.localtime(ts)) if ts else "--:--"


DAYS = (_("Mon"), _("Tue"), _("Wed"), _("Thu"), _("Fri"), _("Sat"), _("Sun."))
MONTHS = (_("Jan"), _("Feb"), _("Mar"), _("Apr"), _("May"), _("Jun"),
          _("Jul"), _("Aug"), _("Sep"), _("Oct"), _("Nov"), _("Dec"))


MONTHS_FULL = (_("January"), _("February"), _("March"), _("April"), _("May."), _("June"), _("July"),
               _("August"), _("September"), _("October"), _("November"), _("December"))


def day_str(ts, year=False, clock=True):
    lt = A.localtime(ts)
    s = "%s %d %s" % (DAYS[lt.tm_wday], lt.tm_mday, MONTHS[lt.tm_mon - 1])
    if year:
        s += " %d" % lt.tm_year
    if clock:
        s += "  %02d:%02d" % (lt.tm_hour, lt.tm_min)
    return s


def day_hm(ts):
    return day_str(ts) if ts else ""


def body_name(b):
    return {"Sun": _("Sun"), "Moon": _("Moon"), "Mercury": _("Mercury"), "Venus": _("Venus"),
            "Mars": _("Mars"), "Jupiter": _("Jupiter"), "Saturn": _("Saturn"),
            "Uranus": _("Uranus"), "Neptune": _("Neptune")}.get(b, b)


def tr(v):
    return _(v) if isinstance(v, str) else v


def ev_title(e):
    try:
        return _(e["fmt"]) % tuple(tr(a) for a in e["args"])
    except Exception:
        return e["title"]


def ev_text(e):
    try:
        return (_(e["tfmt"]) % tuple(tr(a) for a in e["targs"])) if e.get("tfmt") else ""
    except Exception:
        return e["text"]


def start_timer(fn, ms, repeat=True):
    t = eTimer()
    try:
        t.callback.append(fn)
    except AttributeError:
        t.conn = t.timeout.connect(fn)
    t.start(ms, not repeat)
    return t


_CPU_POOL = []


def defer_cpu(fn, *args):
    """Heavy calculations run one at a time in a single worker thread, so they never
    pile up and fight with the GUI for the Python interpreter."""
    if not _CPU_POOL:
        pool = ThreadPool(1, 1, "AstroSkyCPU")
        pool.start()
        reactor.addSystemEventTrigger("during", "shutdown", pool.stop)
        _CPU_POOL.append(pool)
    return deferToThreadPool(reactor, _CPU_POOL[0], fn, *args)


class AstroList(MenuList):
    def __init__(self, font=30, small=24, item=56):
        MenuList.__init__(self, [], enableWrapAround=True, content=eListboxPythonMultiContent)
        self.l.setFont(0, gFont("Regular", sc(font)))
        self.l.setFont(1, gFont("Regular", sc(small)))
        self.l.setItemHeight(sc(item))
        self.item = item

    @staticmethod
    def cell(x, w, text, font=0, color=COL_FG, align=RT_HALIGN_LEFT, h=56, y=0):
        return MultiContentEntryText(pos=(sc(x), sc(y)), size=(sc(w), sc(h)), font=font,
                                     flags=align | RT_VALIGN_CENTER, text=text,
                                     color=color, color_sel=0xffffff)


class RemindMixin(object):
    """BLUE key: remind me before the selected item. The screen defines remind_info(item) -> (key, ts, text)."""

    def remind_setup(self):
        self["key_blue"].setText("")
        self["list"].onSelectionChanged.append(self.remind_key)

    def _remind_cur(self):
        cur = self["list"].getCurrent()
        if not cur:
            return None
        try:
            info = self.remind_info(cur[0])
        except Exception:
            return None
        return info if info and info[1] > time.time() else None

    def remind_key(self):
        from . import reminders as RM
        info = self._remind_cur()
        if not info:
            self["key_blue"].setText("")
        else:
            self["key_blue"].setText(_("Reminder: on") if RM.has(info[0]) else _("Remind me"))

    def toggle_remind(self):
        from . import reminders as RM
        info = self._remind_cur()
        if not info:
            return
        on = RM.toggle(*info)
        self.remind_key()
        self.session.open(MessageBox, (_("I will remind you %d minutes before:\n%s") % (int(cfg.remind_min.value), info[2]))
                          if on else _("Reminder removed."), MessageBox.TYPE_INFO, timeout=4)


class AstroBase(Screen):
    """Common header, clock and colour keys."""

    def __init__(self, session, skin_name, title):
        self.skin = load_skin(skin_name)
        Screen.__init__(self, session)
        self.skinName = skin_name
        self.setTitle(title)
        self["headline"] = Label(title)
        self["date"] = Label("")
        self["hint"] = Label("")
        for k in ("red", "green", "yellow", "blue"):
            self["key_" + k] = Label("")
        self["key_red"].setText(_("Exit"))
        self._clock = start_timer(self._tick, 30000)
        self._tick()
        self["helpActions"] = ActionMap(["HelpActions"], {"displayHelp": self.show_help}, -2)

    def show_help(self):
        from . import help_texts
        title, text = help_texts.text_for(self.__class__.__name__)
        self.session.open(AstroHelp, title, text)

    def _tick(self):
        self["date"].setText(day_str(time.time(), year=True))

    def closed(self):
        return len(self) == 0 or getattr(self, "instance", None) is None

    def run_cpu(self, fn, cb, *args):
        return self.run_bg(fn, cb, *args, _cpu=True)

    def run_bg(self, fn, cb, *args, **kw):
        t0 = time.time()
        name = getattr(fn, "__name__", "job")

        def timed(res):
            dt = time.time() - t0
            if dt > 1.5:
                log("slow: %s.%s took %.1f s" % (self.__class__.__name__, name, dt))
            return res
        d = (defer_cpu if kw.get("_cpu") else deferToThread)(fn, *args)
        d.addCallback(timed)
        d.addCallback(self._alive, cb)
        d.addErrback(self.bg_error)
        return d

    def _alive(self, res, cb):
        """Drop results that arrive after the screen was closed."""
        if self.closed():
            return None
        return cb(res)

    def bg_error(self, failure):
        if self.closed():
            return None
        msg = failure.getErrorMessage() if hasattr(failure, "getErrorMessage") else str(failure)
        try:
            log("%s: %s\n%s" % (self.__class__.__name__, msg, failure.getTraceback()))
        except Exception:
            log("%s: %s" % (self.__class__.__name__, msg))
        if "status" in self:
            self["status"].setText(_("Error: %s") % msg[:120])


class PicMixin(object):
    def init_pic(self):
        self.picload = ePicLoad()
        try:
            self.picload.PictureData.get().append(self._paint)
        except AttributeError:
            self._pconn = self.picload.PictureData.connect(self._paint)

    def show_pic(self, path):
        if "pic" not in self or self["pic"].instance is None:
            return
        w = self["pic"].instance.size().width()
        h = self["pic"].instance.size().height()
        self.picload.setPara((w, h, 1, 1, False, 1, "#00000000"))
        self.picload.startDecode(path)

    def _paint(self, info=None):
        ptr = self.picload.getData()
        if ptr is not None:
            self["pic"].instance.setPixmap(ptr)
            self["pic"].show()


# ================================================================ main screen
DOME_C = (360, 460)
DOME_R = 300
DOT = 30


def fists(alt):
    f = alt / 10.0
    if f < 0.5:
        return _("just above the horizon")
    return _("about %s fists above the horizon (arm stretched)") % (("%.1f" % f).rstrip("0").rstrip("."))


def where_to_look(name, alt, az):
    if alt < 0:
        return _("%s is below the horizon") % name
    return _("%s: look %s (%d°), %d° high") % (
        name, _(A.compass(az)), az, alt) + "\n(" + fists(alt) + ")"


class AstroMain(AstroBase):
    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroMain", "AstroSky")
        self["location"] = Label("")
        self["dome"] = Pixmap()
        for n, t in (("card_n", _("N")), ("card_s", _("S")), ("card_e", _("E")), ("card_w", _("W"))):
            self[n] = Label(t)
        for b in A.BODIES:
            self["dot_" + b] = Pixmap()
            self["lab_" + b] = Label(body_name(b))
        for i, st in enumerate(STARS):
            self["star_%d" % i] = Label("")
            if st[4]:
                self["starlab_%d" % i] = Label(st[0])
        self.banner_items = []
        self.banner_idx = 0
        self["lookat"] = Label(_("Calculating..."))
        self["horizonbg"] = Pixmap()
        self["globe"] = Pixmap()
        self["constl"] = Pixmap()
        for i in range(N_CONST_LABELS):
            self["cn_%d" % i] = Label("")
        self["zone_up"] = Label(_("Above the horizon: visible"))
        self["zone_dn"] = Label(_("Below the horizon: hidden by the Earth"))
        self["panelname"] = Label("")
        self.mode = 0
        self.globe_ts = 0
        self.globe_info = None
        self["moonpic"] = Pixmap()
        self["moontxt"] = Label("")
        self["sunpic"] = Pixmap()
        self["suntxt"] = Label("")
        self["summary"] = Label("")
        self["banner"] = Label("")
        self["status"] = Label("")
        self["list"] = AstroList(font=27, small=22, item=50)
        self["key_green"].setText(_("Space weather"))
        self["key_yellow"].setText(_("News"))
        self["key_blue"].setText(_("Live images"))
        self["hint"].setText(_("OK details  •  ◄► view  •  MENU  •  INFO about  •  HELP"))
        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions", "MenuActions", "InfoActions", "DirectionActions"], {
                "ok": self.details, "cancel": self.close, "red": self.close,
                "green": self.open_sw, "yellow": self.open_news, "blue": self.open_photos,
                "menu": self.setup, "info": self.open_events,
                "left": self.prev_view, "right": self.next_view,
                "up": self.list_up, "down": self.list_down,
            }, -1)
        self.sky = None
        self.night_events = []
        self.month_events = []
        self.now_pos = {}
        self.kp = None
        self.moon_loader = ePicLoad()
        self.sun_loader = ePicLoad()
        self.globe_loader = ePicLoad()
        self._cb = []
        for ld, w in ((self.moon_loader, "moonpic"), (self.sun_loader, "sunpic"), (self.globe_loader, "globe")):
            cb = self._painter(ld, w)
            self._cb.append(cb)
            try:
                ld.PictureData.get().append(cb)
            except AttributeError:
                self._cb.append(ld.PictureData.connect(cb))
        self._live = start_timer(self.update_dome, 60000)
        self._rot = start_timer(self.rotate_banner, 6000)
        self["list"].onSelectionChanged.append(self.sel)
        self.onLayoutFinish.append(self.start)

    def _painter(self, loader, widget):
        def paint(info=None):
            ptr = loader.getData()
            if ptr is not None:
                self[widget].instance.setPixmap(ptr)
                self[widget].show()
        return paint

    def _pic(self, loader, widget, path):
        s = self[widget].instance.size()
        loader.setPara((s.width(), s.height(), 1, 1, False, 1, "#00000000"))
        loader.startDecode(path)

    VIEWS = ("Sky dome", "Horizon view", "Earth globe")

    def list_up(self):
        self["list"].up()

    def list_down(self):
        self["list"].down()

    def next_view(self):
        self.mode = (self.mode + 1) % 3
        self.update_dome()

    def prev_view(self):
        self.mode = (self.mode - 1) % 3
        self.update_dome()

    def apply_view(self):
        m = self.mode
        self["panelname"].setText(u"\u25C4 %s \u25BA" % _(self.VIEWS[m]))
        for w, on in (("dome", m == 0), ("horizonbg", m == 1), ("globe", m == 2),
                      ("zone_up", m == 1), ("zone_dn", m == 1),
                      ("card_n", m < 2), ("card_s", m < 2), ("card_e", m < 2), ("card_w", m < 2)):
            if on:
                self[w].show()
            else:
                self[w].hide()
        if m == 0:
            self["card_n"].setText(_("N"))
            self["card_s"].setText(_("S"))
        else:
            self["card_n"].setText(_("Zenith"))
            self["card_s"].setText(_("Nadir"))

    def _globe_done(self, info):
        self.globe_info = info
        self._pic(self.globe_loader, "globe", "/tmp/AstroSky/globe.png")
        self.sel()

    def _render_globe(self, lat, lon):
        from . import globe
        if not os.path.isdir("/tmp/AstroSky"):
            os.makedirs("/tmp/AstroSky")
        return globe.render(lat, lon, time.time(), "/tmp/AstroSky/globe.png", 300)

    def open_sw(self):
        self.session.open(AstroSpaceWeather)

    def open_news(self):
        self.session.open(AstroNews)

    def open_photos(self):
        self.session.open(AstroPhotos)

    def open_events(self):
        self.session.open(AstroAbout)

    def setup(self):
        items = [(_("Plan of the evening"), "plan"), (_("Observing forecast (3 nights)"), "fc"), (_("Astronomical calendar"), "cal"), (_("Solar system (Sun at the centre)"), "solar"),
                 (_("Deep sky tonight (Messier)"), "dso"), (_("Satellites: ISS passes"), "sat"),
                 (_("Bright comets"), "comets"), (_("Novae and supernovae"), "trans"), (_("Eclipses"), "ecl"), (_("Moon map"), "moonmap"),
                 (_("Rocket launches"), "launch"), (_("Today in space history"), "hist"), (_("Space gallery"), "gallery"), (_("Sky events list"), "events"), (_("Space weather"), "sw"),
                 (_("News"), "news"), (_("Live images"), "live"), (_("My instrument and sky quality"), "tele"), (_("Setup / position"), "setup"),
                 (_("Complete guide"), "help"), (_("About AstroSky"), "about"), (_("Show debug log"), "log")]
        self.session.openWithCallback(self._menu, ChoiceBox, title=_("AstroSky menu"), list=items)

    def _menu(self, choice):
        if not choice:
            return
        k = choice[1]
        if k == "setup":
            self.session.openWithCallback(self.refresh, AstroSetup)
        elif k == "log":
            self.session.open(AstroLog)
        elif k == "help":
            from . import help_texts
            self.session.open(AstroHelp, _("Complete guide"), help_texts.full_text())
        else:
            self.session.open({"moonmap": AstroMoonMap, "launch": AstroLaunches, "hist": AstroHistory,
                               "gallery": AstroGallery, "fc": AstroForecast, "trans": AstroTransients, "plan": AstroPlanner, "comets": AstroComets, "tele": AstroTelescope,
                               "about": AstroAbout, "ecl": AstroEclipses, "dso": AstroDeepSky, "sat": AstroSat, "solar": AstroSolar, "cal": AstroCalendar, "events": AstroEvents,
                               "sw": AstroSpaceWeather, "news": AstroNews, "live": AstroPhotos}[k])

    def start(self):
        if not cfg.located.value:
            self["status"].setText(_("First start: detecting your position..."))
            self.run_bg(S.ip_locate, self._located)
        else:
            self.refresh()

    def _located(self, res):
        city, la, lo, country = res
        cfg.city.value = city or "?"
        cfg.latitude.value = "%.4f" % la
        cfg.longitude.value = "%.4f" % lo
        cfg.located.value = True
        for c in (cfg.city, cfg.latitude, cfg.longitude, cfg.located):
            c.save()
        configfile.save()
        self.refresh()

    def bg_error(self, failure):
        AstroBase.bg_error(self, failure)
        if self.sky is None and not cfg.located.value:
            cfg.located.value = True  # keep the default position and go on
            self.refresh()

    def refresh(self, *args):
        lat, lon = lat_lon()
        self["location"].setText(u"◉ %s   %.4f° %s  %.4f° %s" % (
            cfg.city.value, abs(lat), "N" if lat >= 0 else "S", abs(lon), "E" if lon >= 0 else _("W")))
        self["status"].setText(_("Calculating positions for %s...") % cfg.city.value)
        self.update_dome()
        self.run_cpu(self._calc, self._calc_done, lat, lon)
        self.run_bg(S.sun_image, self._sun_pic)
        self.run_bg(S.kp_now, self._kp)

    def make_tracks(self, now, lat, lon):
        """Object of the night (circle) and tonight's next visible satellite pass (dashed track)."""
        tr = []
        o = getattr(self, "dso", None)
        if o:
            alt, az = A.alt_az(o["ra"] * 15.0, o["dec"], A.day_number(now), lat, lon)
            if alt > 0:
                tr.append(("M%d" % o["m"], [(alt, az)], (255, 120, 210, 255)))
        for p in getattr(self, "iss_passes", []):
            if p.set > now and p.rise - now < 12 * 3600:
                tr.append(("%s %s" % (p.name.split(" ")[0], hm(p.vis_from[0])),
                           [(a, z) for _t, a, z in p.track], (255, 170, 60, 255)))
                break
        return tr

    def _iss_done(self, res):
        self.const_ts = 0
        self.iss_passes = [p for p in res if p.visible]
        if self.sky:
            self.build_summary(getattr(self, "last_w", None))

    def _sun_pic(self, path):
        self._pic(self.sun_loader, "sunpic", path)

    def _kp(self, kp):
        self.kp = kp
        if self.sky:
            self.build_cards()

    def _calc(self, lat, lon):
        sky = A.sky_tonight(lat, lon, float(cfg.min_alt.value))
        n = sky["night"]
        try:
            rises, sets, _t, _a = A._crossings("Sun", n["noon"] - 12 * 3600, n["noon"] + 12 * 3600, lat, lon, -0.833)
            sky["day_len"] = (sets[-1] - rises[0]) if rises and sets else None
        except Exception:
            sky["day_len"] = None
        evs = EV.upcoming(lat, lon, days=2)
        return sky, evs

    def _calc_more(self, lat, lon, night):
        bt = None
        if cfg.bortle.value == "auto" and not cfg.bortle_detected.value:
            try:
                bt = detect_bortle(lat, lon)
            except Exception as e:
                log("light pollution: %r" % e)
        self._bt = bt
        evs = EV.upcoming(lat, lon, days=31)
        dso = None
        try:
            from . import deepsky as D
            dso = D.object_of_the_night(D.tonight(lat, lon, night))
        except Exception:
            log("deepsky", tb=True)
        return evs, dso

    def _more_done(self, res):
        self.month_events, self.dso = res
        bt = getattr(self, "_bt", None)
        if bt:
            cfg.bortle_detected.value = bt[0]
            cfg.bortle_detected.save()
            configfile.save()
            log("light pollution: SQM %.2f -> Bortle %d" % (bt[1], bt[0]))
        self.const_ts = 0
        self.build_summary(getattr(self, "last_w", None))

    def _calc_done(self, res):
        self.sky, evs = res
        night = self.sky["night"]
        t_end = night["noon"] + 86400 + 6 * 3600
        self.night_events = [e for e in evs if e["time"] <= t_end]
        if not getattr(self, "month_events", None):
            self.month_events = evs
        self.const_ts = 0
        self.build_list()
        self.build_cards()
        self.build_summary(None)
        lat, lon = lat_lon()
        self.run_bg(self._weather, self._weather_done, lat, lon)
        self.run_cpu(self._calc_more, self._more_done, lat, lon, night)

    def update_dome(self):
        lat, lon = lat_lon()
        now = time.time()
        cx, cy = DOME_C
        placed = []
        if self["dome"].instance is None:
            return
        self.apply_view()
        if self.mode == 2:  # Earth globe
            draw_const(self, "", now, lat, lon, 40, 140, 640, show=False)
            for b in A.BODIES:
                self.now_pos[b] = A.position(b, now, lat, lon)
                self["dot_" + b].hide()
                self["lab_" + b].hide()
            for i, st in enumerate(STARS):
                self["star_%d" % i].hide()
                if st[4]:
                    self["starlab_%d" % i].hide()
            if now - self.globe_ts > 600 or self.globe_info is None:
                self.globe_ts = now
                self.run_cpu(self._render_globe, self._globe_done, lat, lon)
            else:
                self.sel()
            return
        pts = []
        for b in A.BODIES:
            p = A.position(b, now, lat, lon)
            self.now_pos[b] = p
            dot, lab = self["dot_" + b], self["lab_" + b]
            if dot.instance is None:
                continue
            if self.mode == 1:  # horizon view: E-W vertical plane, also below the horizon
                ca, sa = math.cos(math.radians(p["alt"])), math.sin(math.radians(p["alt"]))
                x = cx - DOME_R * 0.92 * ca if p["az"] < 180 else cx + DOME_R * 0.92 * ca
                y = cy - DOME_R * 0.92 * sa
            elif p["alt"] < 0:
                dot.hide()
                lab.hide()
                continue
            else:
                r = DOME_R * (90.0 - p["alt"]) / 90.0
                x = cx - r * math.sin(math.radians(p["az"]))
                y = cy - r * math.cos(math.radians(p["az"]))
            pts.append((y, x, b))
        if self.mode == 1:  # the two zone captions are obstacles too
            placed += [(cx - 200, cy - 270, 400), (cx - 200, cy + 240, 400)]
        # labels from the top down: each one goes below the ones it would cover
        pts.sort()
        dots = [(x - 16, y - 15, 32, b) for y, x, b in pts]  # labels must not cover the other dots
        # bodies whose dots overlap share one label ("Moon, Saturn")
        groups = []
        for y, x, b in pts:
            for g in groups:
                if abs(g[0] - y) < 24 and abs(g[1] - x) < 24:
                    g[3].append(b)
                    break
            else:
                groups.append([y, x, b, [b]])
        for y, x, b, members in groups:
            for o in members[1:]:
                self["dot_" + o].instance.move(ePoint(sc(x - DOT / 2), sc(y - DOT / 2)))
                self["dot_" + o].show()
                self["lab_" + o].hide()
            dot, lab = self["dot_" + b], self["lab_" + b]
            lab.setText(u", ".join(body_name(m) for m in members))
            dot.instance.move(ePoint(sc(x - DOT / 2), sc(y - DOT / 2)))
            left = x > cx + 80
            lw = 270  # label widget width (skin)
            tw = min(lw, 14 * len(lab.getText()) + 10)  # about how wide the text is
            lx, ly = (x - 18 - lw if left else x + 18), y - 15
            for _i in range(12):
                tx = lx + lw - tw if left else lx  # where the text really is
                hit = [py for px, py, pw in placed if abs(ly - py) < 27 and tx < px + pw and px < tx + tw]
                hit += [py + 5 for px, py, pw, ob in dots if ob not in members and abs(ly - py) < 27 and tx < px + pw and px < tx + tw]
                if not hit:
                    break
                ly = max(hit) + 27
            placed.append((tx, ly, tw))
            lab.instance.move(ePoint(sc(lx), sc(ly)))
            lab.instance.setHAlign(2 if left else 0)
            dot.show()
            lab.show()
        d = A.day_number(now)
        for i, (name, ra_h, dec, mag, lbl) in enumerate(STARS):
            w = self["star_%d" % i]
            if w.instance is None:
                continue
            if self.mode != 0:
                w.hide()
                if lbl:
                    self["starlab_%d" % i].hide()
                continue
            alt, az = A.alt_az(ra_h * 15.0, dec, d, lat, lon)
            wl = self["starlab_%d" % i] if lbl else None
            if alt < 0:
                w.hide()
                if wl:
                    wl.hide()
                continue
            r = DOME_R * (90.0 - alt) / 90.0
            x = cx - r * math.sin(math.radians(az))
            y = cy - r * math.cos(math.radians(az))
            half = w.instance.size().width() / 2.0 / max(SCALE_F, 0.01)
            w.instance.move(ePoint(sc(x - half), sc(y - half)))
            w.show()
            if wl:
                lx, ly = x + 8, y - 12
                if any(abs(ly - py) < 24 and lx < px + pw and px < lx + 120 for px, py, pw in placed) or alt < 4:
                    wl.hide()
                else:
                    placed.append((lx, ly, 120))
                    wl.instance.move(ePoint(sc(lx), sc(ly)))
                    wl.show()
        if self.mode != 0:
            draw_const(self, "", now, lat, lon, 40, 140, 640, show=False)
            self.const_ts = 0
        elif now - getattr(self, "const_ts", 0) > 290:
            self.const_ts = now
            self.sky_tracks = self.make_tracks(now, lat, lon)
            draw_const(self, "", now, lat, lon, 40, 140, 640)
        self.sel()

    def sel(self):
        if self.mode == 2 and self.globe_info:
            gi = self.globe_info
            lat, lon = lat_lon()
            sun_up = self.now_pos.get("Sun", {}).get("alt", 0) > 0
            self["lookat"].setText("\n".join([
                _("You are here: %s  %.2f°, %.2f°") % (cfg.city.value, lat, lon),
                _("Here it is now %s") % (_("day") if sun_up else _("night")),
                _("Sun at the zenith over %.1f°, %.1f°") % gi["sun"],
                _("Moon at the zenith over %.1f°, %.1f°") % gi["moon"]]))
            return
        cur = self["list"].getCurrent() if self["list"].instance else None
        for b in A.BODIES:
            if self["lab_" + b].instance:
                self["lab_" + b].instance.setForegroundColor(gRGB(0xffffff))
        if cur and cur[0] and cur[0]["body"] in self.now_pos:
            b = cur[0]["body"]
            p = self.now_pos[b]
            if self["lab_" + b].instance:
                self["lab_" + b].instance.setForegroundColor(gRGB(COL_ACC))
            txt = [_("NOW %s") % time.strftime("%H:%M"), where_to_look(body_name(b), p["alt"], p["az"])]
            if cur[0]["visible"]:
                txt.append(_("Best at %s: %s, %d° high") % (
                    hm(cur[0]["best_time"]), _(A.compass(cur[0]["best_az"])), cur[0]["best_alt"]))
            self["lookat"].setText("\n".join(txt))
        else:
            up = [body_name(b) for b in A.BODIES if self.now_pos.get(b, {}).get("alt", -1) > 0]
            self["lookat"].setText(_("Sky now (%s). Above the horizon: %s") % (
                time.strftime("%H:%M"), ", ".join(up) or "-"))

    def _weather(self, lat, lon):
        out = {}
        n = self.sky["night"]
        try:
            out["clouds"] = S.night_clouds(S.sky_conditions(lat, lon),
                                           n.get("dusk") or n["sunset"], n.get("dawn") or n["sunrise"])
        except Exception as e:
            out["err"] = str(e)
        if cfg.use_7timer.value:
            try:
                rows = [r for r in S.seeing_7timer(lat, lon)
                        if (n.get("dusk") or 0) <= r["ts"] <= (n.get("dawn") or 0) and r["seeing"]]
                if rows:
                    out["seeing"] = sum(r["seeing"] for r in rows) / len(rows)
                    out["transp"] = sum(r["transparency"] for r in rows) / len(rows)
            except Exception as e:
                print("[AstroSky] 7timer", e)
        return out

    def _weather_done(self, w):
        self.build_summary(w)
        lat, lon = lat_lon()
        self.run_cpu(compute_passes, self._iss_done, lat, lon, 1)
        self["status"].setText(_("Updated %s  -  data: NOAA, NASA, Open-Meteo, 7Timer") % time.strftime("%H:%M"))

    def build_cards(self):
        s = self.sky
        n = s["night"]
        ph = s["moon_phase"]
        moon = [b for b in s["bodies"] if b["body"] == "Moon"][0]
        idx = int(round(ph["age_deg"] / 10.0)) % 36
        self._pic(self.moon_loader, "moonpic", "%s/images/moon/moon_%02d.jpg" % (PLUGIN_PATH, idx))
        self["moontxt"].setText("\n".join([
            _("MOON"),
            _(s["moon_phase_name"]),
            _("%d%% lit, %.1f days") % (round(ph["illum"] * 100), ph["age_days"]),
            u"\u2191 %s    \u2193 %s" % (hm(moon["rise"]), hm(moon["set"])),
            _("Distance %s km") % "{:,}".format(int(moon["dist"] * 6378.14)).replace(",", "."),
        ]))
        dl = s.get("day_len")
        day_len = (_("Daylight %dh %02dm") % (dl // 3600, (dl % 3600) // 60)) if dl else ""
        kp = (_("Kp %.1f - %s") % (self.kp, _(S.kp_label(self.kp)).split(":")[0])) if self.kp is not None else _("Kp: loading...")
        self["suntxt"].setText("\n".join([
            _("SUN (live SDO)"),
            _("Sunset %s") % hm(n["sunset"]),
            _("Sunrise %s") % hm(n["sunrise"]),
            day_len,
            kp,
        ]))

    def build_summary(self, w):
        self.last_w = w
        n = self.sky["night"]
        ph = self.sky["moon_phase"]
        dark = (n["dawn"] - n["dusk"]) if n["dusk"] and n["dawn"] else 0
        lines = [_("Dark sky from %s to %s  (%dh %02dm)") % (
            hm(n["dusk"]), hm(n["dawn"]), dark // 3600, (dark % 3600) // 60) + "  -  Bortle %d" % bortle()]
        if w and w.get("clouds"):
            c = w["clouds"]
            score = 100 - c["avg"] - ph["illum"] * 30 - max(0, bortle() - 3) * 4
            rating = _("EXCELLENT") if score > 75 else _("GOOD") if score > 55 else \
                _("FAIR") if score > 35 else _("POOR")
            txt = _("Night rating: %s  -  clouds %d%%, humidity %d%%, %d°C") % (
                rating, c["avg"], c["hum"], round(c["temp"]))
            if w.get("seeing"):
                txt += _("  -  seeing %.0f/8") % w["seeing"]
            lines.append(txt)
        elif w is not None:
            lines.append(_("Sky conditions not available"))
        else:
            lines.append(_("Loading sky conditions..."))
        self["summary"].setText("\n".join(lines))
        today = [ev_title(e) for e in self.night_events]
        for name, peak, zhr in EV.active_showers(time.time()):
            if not any(_(name) in i for i in today):
                today.append(_("%s active") % _(name))
        for p in getattr(self, "iss_passes", []):
            if p.vis_from[0] < n["noon"] + 86400:
                today.append(_("%s visible at %s from %s, mag %.1f") % (p.name, hm(p.vis_from[0]),
                                                                       _(A.compass(p.vis_from[2])), p.mag))
        items = [_("TONIGHT: %s") % t for t in today] if today else [_("No special events tonight")]
        o = getattr(self, "dso", None)
        if o:
            items.insert(min(len(items), 2), _("OBJECT OF THE NIGHT: %s, mag %.1f, %s %d° at %s - %s") % (
                dso_title(o), o["mag"], _(A.compass(o["best_az"])), o["best_alt"], hm(o["best_t"]), _(o["instrument"])))
        later = [e for e in getattr(self, "month_events", []) if e not in self.night_events]
        for e in later:
            items.append(u"%s:  %s" % (day_str(e["time"], clock=False), ev_title(e)))
        self.banner_items = items
        self.banner_idx = 0
        self.rotate_banner()

    def rotate_banner(self):
        if not self.banner_items:
            return
        i = self.banner_idx % len(self.banner_items)
        n = len(self.banner_items)
        self["banner"].setText(u"\u2605 %s   (%d/%d)" % (self.banner_items[i], i + 1, n) if n > 1
                               else u"\u2605 " + self.banner_items[i])
        self.banner_idx += 1

    def build_list(self):
        C = AstroList.cell
        D = COL_DIM
        rows = [[None, C(0, 190, _("Object"), 1, D, h=50), C(200, 100, _("Rise"), 1, D, h=50),
                 C(310, 100, _("Set"), 1, D, h=50), C(420, 80, _("Mag"), 1, D, h=50),
                 C(510, 300, _("Best view"), 1, D, h=50), C(820, 310, _("Tonight"), 1, D, h=50)]]
        for b in self.sky["bodies"]:
            vis = b["visible"]
            col = COL_OK if vis else COL_DIM
            if vis:
                state = _("Visible %s-%s") % (hm(b["vis_from"]), hm(b["vis_to"]))
                best = "%s  %d° %s" % (hm(b["best_time"]), b["best_alt"], _(A.compass(b["best_az"])))
            else:
                state = _("Below horizon") if b["best_alt"] < 0 else _("Too low / twilight")
                best = "-"
            rows.append([b, C(0, 190, body_name(b["body"]), 0, COL_ACC if vis else COL_FG, h=50),
                         C(200, 100, hm(b["rise"]), h=50), C(310, 100, hm(b["set"]), h=50),
                         C(420, 80, "%.1f" % b["mag"], h=50),
                         C(510, 300, best, 0, col, h=50), C(820, 310, state, 0, col, h=50)])
        self["list"].setList(rows)
        self["list"].moveToIndex(1)
        self.sel()

    def details(self):
        cur = self["list"].getCurrent()
        if cur and cur[0]:
            self.session.open(AstroDetail, cur[0], self.sky)


def nasa_photo(p, prefix):
    """NASA library pictures: some 'medium' files are not public, so try smaller sizes too."""
    name = "%s_%s.jpg" % (prefix, re.sub(r"\W", "", p["id"])[:40])
    last = None
    for url in (p["medium"], p["medium"].replace("~medium", "~small"), p["thumb"]):
        try:
            return S.download_image(url, name, 30 * 86400)
        except Exception as e:
            last = e
    raise last


def day_text(lat, lon, t0, evs):
    info = EV.day_info(lat, lon, t0)
    sr, ss, _t = info["Sun"]
    mr, ms, _t = info["Moon"]
    L = [day_str(t0, year=True, clock=False).upper(), "",
         _("Sun:  rises %s  -  sets %s") % (hm(sr), hm(ss)),
         _("Moon: rises %s  -  sets %s") % (hm(mr), hm(ms)),
         _("Moon: %s, %d%% lit") % (_(info["phase_name"]), round(info["phase"]["illum"] * 100)), ""]
    if not evs:
        L.append(_("No events on this day."))
    for e in evs:
        L.append(u"\u2605 %s  %s" % (hm(e["time"]), ev_title(e)))
        txt = ev_text(e)
        if txt:
            L.append("     " + txt)
        bv = EV.best_visibility(e, lat, lon)
        if bv:
            L.append("     " + _("Best visibility: %s, %s %d° high") % (
                day_str(bv[0]), _(A.compass(bv[2])), bv[1]))
        L.append("")
    act = EV.active_showers(t0 + 43200)
    if act:
        L.append(_("Active meteor showers: %s") % ", ".join(_(a[0]) for a in act))
    return "\n".join(L)


def event_query(evs, phase_name):
    """Search words for the NASA image library."""
    order = ("eclipse", "meteor", "opp", "conj", "apsis", "season", "quad", "elong", "moon")
    for typ in order:
        for e in evs:
            if e["type"] != typ:
                continue
            a = [x for x in e.get("args", ()) if isinstance(x, str)]
            if typ == "eclipse":
                return a[0] if a else "eclipse"
            if typ == "meteor":
                return a[0].split()[-1] + " meteor shower"
            if typ == "conj":
                other = a[1].split(" (")[0] if len(a) > 1 else "Moon"
                return other if other not in ("Moon",) else "Moon"
            if typ == "apsis":
                return "supermoon" if "perigee" in e["fmt"] else "Moon"
            if typ == "season":
                return "solstice" if "solstice" in a[0] else "equinox"
            if typ == "moon":
                return {"Full Moon": "full moon", "New Moon": "new moon"}.get(a[0], "Moon")
            return a[0] if a else "night sky"
    return {"Full Moon": "full moon"}.get(phase_name, "night sky stars")


def place_sky(scr, prefix, ts, lat, lon, cx, cy, R):
    """Position planets and stars of a dome block built by make_skins.dome_block."""
    placed = []
    d = A.day_number(ts)
    for b in A.BODIES:
        p = A.position(b, ts, lat, lon)
        dot, lab = scr[prefix + "dot_" + b], scr[prefix + "lab_" + b]
        if dot.instance is None:
            continue
        if p["alt"] < 0:
            dot.hide()
            lab.hide()
            continue
        r = R * (90.0 - p["alt"]) / 90.0
        x = cx - r * math.sin(math.radians(p["az"]))
        y = cy - r * math.cos(math.radians(p["az"]))
        dot.instance.move(ePoint(sc(x - 13), sc(y - 13)))
        left = x > cx + R * 0.4
        lx, ly = (x - 177 if left else x + 16), y - 14
        for _i in range(6):
            if any(abs(ly - py) < 26 and abs(lx - px) < 150 for px, py in placed):
                ly += 26
        placed.append((lx, ly))
        lab.instance.move(ePoint(sc(lx), sc(ly)))
        lab.instance.setHAlign(2 if left else 0)
        dot.show()
        lab.show()
    for i, (name, ra_h, dec, mag, lbl) in enumerate(STARS):
        w = scr[prefix + "star_%d" % i]
        if w.instance is None:
            continue
        alt, az = A.alt_az(ra_h * 15.0, dec, d, lat, lon)
        wl = scr[prefix + "starlab_%d" % i] if lbl else None
        if alt < 0:
            w.hide()
            if wl:
                wl.hide()
            continue
        r = R * (90.0 - alt) / 90.0
        x = cx - r * math.sin(math.radians(az))
        y = cy - r * math.cos(math.radians(az))
        half = w.instance.size().width() / 2.0 / max(SCALE_F, 0.01)
        w.instance.move(ePoint(sc(x - half), sc(y - half)))
        w.show()
        if wl:
            lx, ly = x + 7, y - 11
            if alt < 4 or any(abs(ly - py) < 22 and abs(lx - px) < 110 for px, py in placed):
                wl.hide()
            else:
                placed.append((lx, ly))
                wl.instance.move(ePoint(sc(lx), sc(ly)))
                wl.show()


def draw_const(scr, prefix, ts, lat, lon, x0, y0, size, show=True):
    """Constellation lines (PNG drawn in Python) and names over a sky dome."""
    w = scr[prefix + "constl"]
    labs = [scr[prefix + "cn_%d" % i] for i in range(N_CONST_LABELS)]
    max_mag = float(cfg.star_mag.value or 0)
    if not show or (not cfg.const_lines.value and not max_mag) or w.instance is None:
        w.hide()
        for lb in labs:
            lb.hide()
        return
    def job():
        from . import constellations as CO
        if not os.path.isdir("/tmp/AstroSky"):
            os.makedirs("/tmp/AstroSky")
        path = "/tmp/AstroSky/const_%s%d.png" % (prefix or "main", int(ts) % 2)
        tracks = getattr(scr, "sky_tracks", None)
        return path, CO.render_lines(path, ts, lat, lon, size=sc(size), dome=size, R=300.0 * size / 640.0,
                                     tracks=tracks, lines=cfg.const_lines.value, max_mag=max_mag,
                                     max_labels=N_CONST_LABELS if size >= 600 else 14)

    def done(r):
        if w.instance is None:
            return
        from Tools.LoadPixmap import LoadPixmap
        path, res = r
        w.instance.setPixmap(LoadPixmap(path, cached=False))
        w.show()
        _const_labels(labs, res, x0, y0)
    d = defer_cpu(job)
    d.addCallback(done)
    d.addErrback(lambda f: log("constellations: %s" % f.getErrorMessage()))


def _const_labels(labs, res, x0, y0):
    for i, lb in enumerate(labs):
        if i < len(res) and lb.instance:
            name, x, y = res[i]
            lb.setText(_(name))
            lb.instance.move(ePoint(sc(x0 + x + 6), sc(y0 + y + 4)))
            lb.show()
        else:
            lb.hide()


def dome_widgets(scr, prefix):
    scr[prefix + "dome"] = Pixmap()
    scr[prefix + "constl"] = Pixmap()
    for i in range(N_CONST_LABELS):
        scr[prefix + "cn_%d" % i] = Label("")
    for n in ("N", "S", "E", "W"):
        scr[prefix + "card_" + n] = Label(_(n))
    for b in A.BODIES:
        scr[prefix + "dot_" + b] = Pixmap()
        scr[prefix + "lab_" + b] = Label(body_name(b))
    for i, st in enumerate(STARS):
        scr[prefix + "star_%d" % i] = Label("")
        if st[4]:
            scr[prefix + "starlab_%d" % i] = Label(st[0])


# ================================================================ day page
class AstroDay(PicMixin, AstroBase):
    TIMES = ((21, 0), (0, 1), (5, 1))  # hour, day offset

    def __init__(self, session, t0, evs):
        AstroBase.__init__(self, session, "AstroDay", day_str(t0, year=True, clock=False))
        dome_widgets(self, "d_")
        self["domewhen"] = Label("")
        self["moonpic"] = Pixmap()
        self["moontxt"] = Label("")
        self["pic"] = Pixmap()
        self["caption"] = Label(_("Loading photos..."))
        self["detail"] = ScrollLabel("")
        self["key_green"].setText(_("Sky time"))
        self["key_yellow"].setText(_("< Photo"))
        self["key_blue"].setText(_("Photo >"))
        self["hint"].setText(_("◄► day  •  CH+/- scroll"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions", "ChannelSelectBaseActions"], {
            "cancel": self.close, "red": self.close, "ok": self.close,
            "green": self.next_time, "yellow": self.prev_photo, "blue": self.next_photo,
            "left": self.prev_day, "right": self.next_day,
            "up": self["detail"].pageUp, "down": self["detail"].pageDown,
            "nextBouquet": self["detail"].pageUp, "prevBouquet": self["detail"].pageDown}, -1)
        self.t0, self.evs = t0, evs
        self.tidx = 0
        self.photos = []
        self.pidx = 0
        self.moon_loader = ePicLoad()
        self._mcb = self._moon_paint
        try:
            self.moon_loader.PictureData.get().append(self._mcb)
        except AttributeError:
            self._mconn = self.moon_loader.PictureData.connect(self._mcb)
        self.init_pic()
        self.onLayoutFinish.append(self.build)

    def _moon_paint(self, info=None):
        ptr = self.moon_loader.getData()
        if ptr is not None:
            self["moonpic"].instance.setPixmap(ptr)

    def prev_day(self):
        self._goto(-1)

    def next_day(self):
        self._goto(1)

    def _goto(self, delta):
        lt = time.localtime(self.t0 + delta * 86400 + 7200)
        self.t0 = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
        self.evs = None
        self.build()

    def build(self):
        lat, lon = lat_lon()
        self["headline"].setText(day_str(self.t0, year=True, clock=False))
        if self.evs is None:
            self["detail"].setText(_("Calculating..."))
            self.run_cpu(EV.upcoming, self._evs_done, lat, lon, 1, self.t0, self.t0 + 86400)
            return
        self.run_cpu(self._prep, self._prep_done, lat, lon, self.t0, self.evs)
        self.draw_sky()

    def _prep(self, lat, lon, t0, evs):
        return t0, EV.day_info(lat, lon, t0), day_text(lat, lon, t0, evs)

    def _prep_done(self, res):
        t0, info, text = res
        if t0 != self.t0:
            return
        ph = info["phase"]
        idx = int(round(ph["age_deg"] / 10.0)) % 36
        s = self["moonpic"].instance.size()
        self.moon_loader.setPara((s.width(), s.height(), 1, 1, False, 1, "#00000000"))
        self.moon_loader.startDecode("%s/images/moon/moon_%02d.jpg" % (PLUGIN_PATH, idx))
        mr, ms, _t = info["Moon"]
        dist = A.moon_ecliptic(A.day_number(self.t0 + 43200))[2] * 6378.14
        self["moontxt"].setText("\n".join([
            _("MOON"), _(info["phase_name"]),
            _("%d%% lit, %.1f days") % (round(ph["illum"] * 100), ph["age_days"]),
            u"\u2191 %s    \u2193 %s" % (hm(mr), hm(ms)),
            _("Distance %s km") % "{:,}".format(int(dist)).replace(",", ".")]))
        self["detail"].setText(text)
        q = event_query(self.evs, info["phase_name"])
        self["caption"].setText(_("Searching NASA photos: %s...") % q)
        self.run_bg(S.nasa_images, self._photos, q)

    def _evs_done(self, evs):
        self.evs = evs
        self.build()

    def draw_sky(self):
        lat, lon = lat_lon()
        h, off = self.TIMES[self.tidx]
        lt = time.localtime(self.t0 + off * 86400 + 7200)
        ts = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, h, 0, 0, 0, 0, -1))
        self["domewhen"].setText(_("Sky at %s") % day_str(ts))
        place_sky(self, "d_", ts, lat, lon, 70 + 260, 150 + 260, 300 * 520 / 640.0)
        draw_const(self, "d_", ts, lat, lon, 70, 150, 520)

    def next_time(self):
        self.tidx = (self.tidx + 1) % len(self.TIMES)
        self.draw_sky()

    def _photos(self, res):
        self.photos = res
        self.pidx = 0
        self.show_photo()

    def show_photo(self):
        if not self.photos:
            self["caption"].setText(_("No photos found"))
            return
        p = self.photos[self.pidx % len(self.photos)]
        self["caption"].setText(u"%s  (%d/%d)  NASA %s" % (p["title"][:80], self.pidx % len(self.photos) + 1,
                                                          len(self.photos), p["date"]))
        self.run_bg(self._dl, self.show_pic, p)

    def _dl(self, p):
        return nasa_photo(p, "day")

    def prev_photo(self):
        self.pidx -= 1
        self.show_photo()

    def next_photo(self):
        self.pidx += 1
        self.show_photo()


# ================================================================ calendar
EV_COL = {"meteor": 0xc8a0ff, "eclipse": 0xff7755, "opp": COL_ACC, "conj": 0x9fd0ff,
          "moon": COL_FG, "season": COL_ACC, "apsis": 0xb0b8d0, "quad": 0xb0b8d0, "elong": 0x9fd0ff}


class AstroCalendar(AstroBase):
    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroCalendar", _("Astronomical calendar"))
        for i in range(7):
            self["wd_%d" % i] = Label(DAYS[i])
        for i in range(42):
            self["cell_%d" % i] = Label("")
        self["selframe"] = Pixmap()
        self["detail"] = ScrollLabel(_("Calculating..."))
        self["key_green"].setText(_("Events list"))
        self["key_yellow"].setText(_("< Month"))
        self["key_blue"].setText(_("Month >"))
        self["hint"].setText(_("Arrows: day  •  CH+/- scroll"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions", "ChannelSelectBaseActions"], {
            "cancel": self.close, "red": self.close, "ok": self.open_day,
            "green": self.open_list, "yellow": self.prev_month, "blue": self.next_month,
            "left": self.left, "right": self.right, "up": self.up, "down": self.down,
            "nextBouquet": self["detail"].pageUp, "prevBouquet": self["detail"].pageDown}, -1)
        lt = time.localtime()
        self.year, self.month, self.day = lt.tm_year, lt.tm_mon, lt.tm_mday
        self.events = []
        self.onLayoutFinish.append(self.load)

    # navigation
    def _ndays(self):
        t0, t1 = EV.month_range(self.year, self.month)
        return int(round((t1 - t0) / 86400.0))

    def _first_wd(self):
        return time.localtime(EV.month_range(self.year, self.month)[0]).tm_wday

    def step_day(self, delta):
        d = self.day + delta
        if d < 1:
            self.prev_month(last=True)
            return
        if d > self._ndays():
            self.next_month()
            return
        self.day = d
        self.paint()

    def left(self):
        self.step_day(-1)

    def right(self):
        self.step_day(1)

    def up(self):
        self.step_day(-7)

    def down(self):
        self.step_day(7)

    def prev_month(self, last=False):
        self.year, self.month = (self.year - 1, 12) if self.month == 1 else (self.year, self.month - 1)
        self.day = self._ndays() if last else 1
        self.load()

    def next_month(self):
        self.year, self.month = (self.year + 1, 1) if self.month == 12 else (self.year, self.month + 1)
        self.day = 1
        self.load()

    def open_list(self):
        self.session.open(AstroEvents)

    # data
    def load(self):
        self["headline"].setText(_("Astronomical calendar - %s %d") % (MONTHS_FULL[self.month - 1], self.year))
        self["detail"].setText(_("Calculating..."))
        lat, lon = lat_lon()
        t0, t1 = EV.month_range(self.year, self.month)
        self.run_cpu(EV.upcoming, self.done, lat, lon, 31, t0, t1)

    def done(self, evs):
        self.events = evs
        self.day_cache = {}
        self.paint()

    def day_events(self, day):
        t0 = time.mktime((self.year, self.month, day, 0, 0, 0, 0, 0, -1))
        return t0, [e for e in self.events if t0 <= e["time"] < t0 + 86400]

    def paint(self):
        first = self._first_wd()
        nd = self._ndays()
        lt = time.localtime()
        for i in range(42):
            w = self["cell_%d" % i]
            day = i - first + 1
            if day < 1 or day > nd:
                w.setText("")
                if w.instance:
                    w.instance.setBackgroundColor(gRGB(0x0a0f1e))
                continue
            t0, evs = self.day_events(day)
            ill = A.moon_phase(A.day_number(t0 + 43200))["illum"] * 100
            lines = ["%d    ☽%d%%" % (day, ill)]
            for e in evs[:2]:
                lines.append(EV.ICONS.get(e["type"], "★") + " " + ev_title(e))
            if len(evs) > 2:
                lines.append(_("+%d more") % (len(evs) - 2))
            w.setText("\n".join(lines))
            if w.instance:
                sel = day == self.day
                today = (lt.tm_year, lt.tm_mon, lt.tm_mday) == (self.year, self.month, day)
                w.instance.setBackgroundColor(gRGB(0x3a4a78 if sel else (0x1c2a4a if evs else 0x141b30)))
                w.instance.setForegroundColor(gRGB(COL_ACC if today else COL_FG))
        idx = first + self.day - 1
        if self["selframe"].instance:
            self["selframe"].instance.move(ePoint(sc(60 + (idx % 7) * 172 - 4), sc(156 + (idx // 7) * 138 - 4)))
            self["selframe"].show()
        self.show_day()

    def show_day(self):
        t0, evs = self.day_events(self.day)
        cache = getattr(self, "day_cache", {})
        if t0 in cache:
            self["detail"].setText(cache[t0] + "\n\n" + _("OK: open the day with sky map and photos"))
        else:
            self["detail"].setText(day_str(t0, year=True, clock=False).upper() + "\n\n" + _("Calculating..."))
            if not hasattr(self, "_dtimer"):
                self._dtimer = start_timer(self._launch_day, 400, repeat=False)
            self._dtimer.start(400, True)

    def _launch_day(self):
        t0, evs = self.day_events(self.day)
        if t0 in getattr(self, "day_cache", {}):
            return self.show_day()
        lat, lon = lat_lon()
        self.run_cpu(self._one_day, self._one_done, lat, lon, t0, evs)

    def _one_day(self, lat, lon, t0, evs):
        return t0, day_text(lat, lon, t0, evs)

    def _one_done(self, res):
        t0, txt = res
        if not hasattr(self, "day_cache"):
            self.day_cache = {}
        self.day_cache[t0] = txt
        if self.day_events(self.day)[0] == t0:
            self.show_day()

    def _all_days(self, lat, lon, items):
        out = {}
        for t0, evs in items:
            out[t0] = day_text(lat, lon, t0, evs)
        return out

    def _all_done(self, res):
        if not hasattr(self, "day_cache"):
            self.day_cache = {}
        self.day_cache.update(res)

    def open_day(self):
        t0, evs = self.day_events(self.day)
        self.session.open(AstroDay, t0, evs)


# ================================================================ solar system
MAP_X, MAP_Y = 40, 112
SOL_BODIES = ("Mercury", "Venus", "Earth", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune")
OUTER_BODIES = ("134340 Pluto", "136199 Eris", "136472 Makemake", "136108 Haumea", "90377 Sedna")
try:
    from enigma import BT_SCALE, BT_KEEP_ASPECT_RATIO
    PIX_FLAGS = BT_SCALE | BT_KEEP_ASPECT_RATIO
except ImportError:
    PIX_FLAGS = 0


def _pix(path):
    from Tools.LoadPixmap import LoadPixmap
    try:
        return LoadPixmap(path, cached=True)
    except TypeError:
        return LoadPixmap(path)


AU_KM = 149597870.7
# Animation: at 2 days per step Uranus and Neptune move about 0.1 pixels, so they look still
ANIM_MS = 150
ANIM_STEPS = (1, 2, 5, 10, 20, 50)  # days per step


class AstroSolar(AstroBase):
    """Navigable solar-system map (zoom 1-8, pan) with a detailed object list."""

    def __init__(self, session):
        from . import solar_draw as SD
        AstroBase.__init__(self, session, "AstroSolar", _("Solar system"))
        for w in ("starbg", "orbits", "overlay", "em_bg", "earth_s", "earth_l", "em_moon"):
            self[w] = Pixmap()
        for w in ("zoomname", "when", "navinfo", "em_moonlab", "em_sun"):
            self[w] = Label("")
        for b in SOL_BODIES:
            self["p_" + b.lower()] = Pixmap()
            self["pl_" + b.lower()] = Label(body_name(b) if b != "Earth" else _("Earth"))
        for i in range(10):
            self["sb_%d" % i] = Label("")
            self["sbl_%d" % i] = Label("")
        for i in range(3):
            self["pr_%d" % i] = Label("")
            self["prl_%d" % i] = Label(SD.PROBES[i][0])
        self["list"] = AstroList(font=28, small=21, item=96)
        self["key_green"].setText(_("Now"))
        self["key_yellow"].setText(_("Play / Pause"))
        self["key_blue"].setText(_("Speed"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions",
                                     "ChannelSelectBaseActions", "InfoActions"], {
            "cancel": self.close, "red": self.close, "ok": self.toggle_nav,
            "green": self.now, "yellow": self.play, "blue": self.speed, "info": self.earth_view,
            "left": self.key_left, "right": self.key_right, "up": self.key_up, "down": self.key_down,
            "nextBouquet": self.zoom_in, "prevBouquet": self.zoom_out}, -1)
        self["numbers"] = ActionMap(["NumberActions"], dict(
            (str(n), getattr(self, "zoom_%d" % n)) for n in range(1, 9)), -1)
        self.ts = time.time()
        self.level = SD.DEFAULT_LEVEL
        self.pan = [0.0, 0.0]
        self.nav = False
        self.follow = None
        self.earthview = 0
        self.step = 10
        self._placed = {}
        self.playing = False
        self.smalls = []
        self.tonight = {}
        self.tonight_day = None
        self.busy_orbits = False
        self.busy_overlay = False
        self.globe_busy = False
        self.orbit_key = None
        self.pos = {}
        self._anim = start_timer(self.tick, ANIM_MS)
        self._anim.stop()
        # live mode: follow the real clock; the list numbers refresh every N seconds,
        # the map itself (heavier PNG rendering) once a minute
        self.live = True
        self._live_sec = int(cfg.solar_live.value or 0)
        self._live_acc = 0
        self._live = start_timer(self.live_tick, 1000)
        self._live.stop()
        if self._live_sec:
            self._live.start(self._live_sec * 1000, False)
        self.onClose.append(self._stop_timers)
        self.em_loader = ePicLoad()
        self.eg_loader = ePicLoad()
        for ld, cb in ((self.em_loader, self._em_paint), (self.eg_loader, self._eg_paint)):
            try:
                ld.PictureData.get().append(cb)
            except AttributeError:
                setattr(self, "_c%d" % id(ld), ld.PictureData.connect(cb))
        self._keep = [self._em_paint, self._eg_paint]
        self["list"].onSelectionChanged.append(self.sel_changed)
        self.onLayoutFinish.append(self.start)

    # ------------------------------------------------------------ zoom / keys
    def _zoom(self, lv):
        from . import solar_draw as SD
        self.level = max(0, min(len(SD.LEVELS) - 1, lv))
        if self.level <= SD.DEFAULT_LEVEL and not self.nav:
            self.pan = [0.0, 0.0]
        self.draw()

    def zoom_in(self):
        self._zoom(self.level + 1)

    def zoom_out(self):
        self._zoom(self.level - 1)

    def zoom_1(self):
        self._zoom(0)

    def zoom_2(self):
        self._zoom(1)

    def zoom_3(self):
        self._zoom(2)

    def zoom_4(self):
        self._zoom(3)

    def zoom_5(self):
        self._zoom(4)

    def zoom_6(self):
        self._zoom(5)

    def zoom_7(self):
        self._zoom(6)

    def zoom_8(self):
        self._zoom(7)

    def toggle_nav(self):
        self.nav = not self.nav
        if self.nav:
            self.follow = None
        else:
            self.sel_changed()
        self.update_hint()

    def update_hint(self):
        if self.nav:
            self["hint"].setText(_("NAVIGATION: arrows move the map  •  OK back to list"))
        else:
            self["hint"].setText(_("▲▼ object  •  ◄► day  •  CH+/- or 1-8 zoom  •  OK navigate  •  INFO Earth"))

    def key_left(self):
        if self.nav:
            self.pan[0] += 110
            self.draw()
        else:
            self.ts -= 86400
            self.live = False
            self.draw()

    def key_right(self):
        if self.nav:
            self.pan[0] -= 110
            self.draw()
        else:
            self.ts += 86400
            self.live = False
            self.draw()

    def key_up(self):
        if self.nav:
            self.pan[1] += 110
            self.draw()
        else:
            self["list"].up()

    def key_down(self):
        if self.nav:
            self.pan[1] -= 110
            self.draw()
        else:
            self["list"].down()

    def now(self):
        self.ts = time.time()
        self.live = True
        self.draw()

    def live_tick(self):
        if self.closed() or not self.live or self.playing:
            return
        self.ts = time.time()
        self._live_acc += self._live_sec
        if self._live_acc >= 60 or self.earthview:
            if self._live_acc >= 60 or not self.earthview:
                self._live_acc = 0
                self.draw()
            return
        self.set_when()
        if self.tonight:
            self.build_list()

    def set_when(self):
        if self.live and self._live_sec:
            lt = A.localtime(self.ts)
            self["when"].setText(day_str(self.ts, year=True, clock=False) + u"  %02d:%02d:%02d  \u25cf " % (lt.tm_hour, lt.tm_min, lt.tm_sec) + _("LIVE"))
        else:
            self["when"].setText(day_str(self.ts, year=True, clock=False) + (u"  \u25b6" if self.playing else ""))

    def _stop_timers(self):
        for t in (self._anim, self._live):
            try:
                t.stop()
            except Exception:
                pass

    def play(self):
        self.playing = not self.playing
        if self.playing:
            self.live = False
            self.show_speed()
            self._anim.start(ANIM_MS, False)
        else:
            self._anim.stop()
            self.draw()

    def speed(self):
        self.step = ANIM_STEPS[(ANIM_STEPS.index(self.step) + 1) % len(ANIM_STEPS)]
        self.show_speed()

    def day_step(self):
        # the Moon goes round in 27 days: more than 1 day per step would make it jump
        return 1 if self.earthview else self.step

    def show_speed(self):
        self["navinfo"].setText(_("Speed: %d days per step") % self.day_step())

    def tick(self):
        self.ts += self.day_step() * 86400
        self.draw(fast=True)

    def sel_changed(self):
        if getattr(self, "_building", False):
            return  # setList()/moveToIndex() fire this too: avoid draw -> build_list -> draw loops
        cur = self["list"].getCurrent()
        if cur and not self.nav:
            from . import solar_draw as SD
            key = cur[0]["key"]
            if key == self.follow:
                return
            self.follow = key
            if self.level > SD.DEFAULT_LEVEL:
                self.draw()

    # ------------------------------------------------------------ data
    def start(self):
        self.update_hint()
        self.draw()
        self.run_bg(self._load_smalls, self._smalls_done)

    def _load_smalls(self):
        out = S.small_bodies()
        for n in OUTER_BODIES:
            try:
                out.append(S.small_body(n))
            except Exception as e:
                log("sbdb %s %r" % (n, e))
        return out

    def _smalls_done(self, res):
        self.smalls = res
        self.orbit_key = None
        self.draw()

    def _tonight(self, ts):
        lat, lon = lat_lon()
        sky = A.sky_tonight(lat, lon, float(cfg.min_alt.value), ts=ts)
        return dict((b["body"], b) for b in sky["bodies"])

    def _tonight_done(self, res):
        self.tonight = res
        self.build_list()

    # ------------------------------------------------------------ drawing
    def _screen_xy(self, x, y):
        return MAP_X + x, MAP_Y + y

    def _place(self, wname, lname, x, y, size, label=None):
        from . import solar_draw as SD
        w, lw = self[wname], self[lname] if lname else None
        if w.instance is None:
            return
        # the icon may stick out a little: Neptune runs along the edge of the map
        if not SD.on_map(x, y, -min(size / 2.0, 8)):
            w.hide()
            if lw:
                lw.hide()
            return
        sx, sy = self._screen_xy(x, y)
        right = x > SD.MAP - 190
        spot = (sc(sx - size / 2.0), sc(sy - size / 2.0),
                sc(sx - size / 2.0 - 156 if right else sx + size / 2.0 + 4), sc(sy - 12), right)
        moved = self._placed.get(wname) != spot  # skip useless moves (flicker on OpenPLi)
        self._placed[wname] = spot
        if moved:
            w.instance.move(ePoint(spot[0], spot[1]))
        w.show()
        if lw:
            if moved:
                lw.instance.move(ePoint(spot[2], spot[3]))
                lw.instance.setHAlign(2 if right else 0)
            if label is not None:
                lw.setText(label)
            lw.show()

    def compute(self):
        """Heliocentric positions of everything at self.ts (map coordinates, no pan)."""
        from . import solar_draw as SD
        d = A.day_number(self.ts)
        year = 2000.0 + (self.ts - 946684800.0) / (365.25 * 86400.0)
        pos = {}
        for b in SOL_BODIES:
            lon, r = A.heliocentric(b, d)
            pos[b] = {"lon": lon, "r": r}
        for el in self.smalls:
            inf = SD.small_body_info(el, d)
            inf["el"] = el
            pos["sb:" + el["name"]] = inf
        for p in SD.PROBES:
            lon, r = SD.probe_pos(p, year)
            pos["pr:" + p[0]] = {"lon": lon, "r": r}
        self.pos = pos
        return d

    def draw(self, fast=False):
        from . import solar_draw as SD
        if self.earthview:
            self.draw_earth(fast)
            return
        d = self.compute()
        # follow the selected object on zoomed-in levels
        if self.follow and self.follow in self.pos and self.level > SD.DEFAULT_LEVEL and not self.nav:
            p = self.pos[self.follow]
            rr = SD.rho(p["r"], self.level)
            self.pan = [-rr * math.cos(math.radians(p["lon"])), rr * math.sin(math.radians(p["lon"]))]
        elif self.level <= SD.DEFAULT_LEVEL and not self.nav:
            self.pan = [0.0, 0.0]
        pan = tuple(self.pan)
        # planets
        for b in SOL_BODIES:
            x, y = SD.xy(self.pos[b]["lon"], self.pos[b]["r"], self.level, pan)
            self.pos[b]["xy"] = (x, y)
            self._place("p_" + b.lower(), "pl_" + b.lower(), x, y, 40)
        for i in range(10):
            if i < len(self.smalls):
                el = self.smalls[i]
                p = self.pos["sb:" + el["name"]]
                x, y = SD.xy(p["lon"], p["r"], self.level, pan)
                p["xy"] = (x, y)
                self._place("sb_%d" % i, "sbl_%d" % i, x, y, 10, el["name"])
            else:
                self["sb_%d" % i].hide()
                self["sbl_%d" % i].hide()
        for i, pr in enumerate(SD.PROBES):
            p = self.pos["pr:" + pr[0]]
            x, y = SD.xy(p["lon"], p["r"], self.level, pan)
            self._place("pr_%d" % i, "prl_%d" % i, x, y, 10)
        self.set_when()
        self["zoomname"].setText(_("Zoom %d/8: %s") % (self.level + 1, _(SD.LEVELS[self.level][0])) +
                                 (_("  -  bar = 1 AU") if SD.LEVELS[self.level][1] == "lin" else ""))
        for w in ("em_bg", "earth_s", "earth_l", "em_moon", "em_moonlab", "em_sun"):
            self[w].hide()
        self["orbits"].show()
        key = (self.level, int(pan[0]), int(pan[1]), len(self.smalls))
        if key != self.orbit_key and not self.busy_orbits:
            self.busy_orbits = True
            self.orbit_key = key
            dd = defer_cpu(self._render_orbits, self.level, pan, d, list(self.smalls))
            dd.addCallback(self._orbits_done)
            dd.addErrback(self._layer_fail)
        if fast:
            self["overlay"].hide()
            return
        # tonight's visibility (recomputed once per day)
        day = int((self.ts + 3600) // 86400)
        if day != self.tonight_day:
            self.tonight_day = day
            self.run_cpu(self._tonight, self._tonight_done, self.ts)
        else:
            self.build_list()
        planets = []
        for b in SOL_BODIES:
            x, y = self.pos[b]["xy"]
            planets.append((b, x, y, self.visible(b)))
        if not self.busy_overlay:
            self.busy_overlay = True
            dd = defer_cpu(self._render_overlay, self.level, pan, d, planets)
            dd.addCallback(self._overlay_done)
            dd.addErrback(self._layer_fail)

    def visible(self, b):
        row = self.tonight.get(b)
        return bool(row and row["visible"])

    def _tmp(self, name):
        if not os.path.isdir("/tmp/AstroSky"):
            os.makedirs("/tmp/AstroSky")
        self._flip = not getattr(self, "_flip", False)
        return "/tmp/AstroSky/%s_%d.png" % (name, int(self._flip))

    def _render_orbits(self, level, pan, d, smalls):
        from . import solar_draw as SD
        path = self._tmp("orb")
        SD.render_orbits(path, sc(SD.MAP), level, pan, d, smalls)
        return path

    def _render_overlay(self, level, pan, d, planets):
        from . import solar_draw as SD
        path = self._tmp("ov")
        SD.render_overlay(path, sc(SD.MAP), level, pan, d, planets)
        return path

    def _orbits_done(self, path):
        from Tools.LoadPixmap import LoadPixmap
        self.busy_orbits = False
        if self.closed():
            return
        if self["orbits"].instance:
            self["orbits"].instance.setPixmap(LoadPixmap(path, cached=False))
        if self.playing or (self.orbit_key and self.orbit_key[1:3] != (int(self.pan[0]), int(self.pan[1]))):
            self.draw(fast=self.playing)

    def _overlay_done(self, path):
        from Tools.LoadPixmap import LoadPixmap
        self.busy_overlay = False
        if self.closed():
            return
        if self["overlay"].instance and not self.playing:
            self["overlay"].instance.setPixmap(LoadPixmap(path, cached=False))
            self["overlay"].show()

    def _layer_fail(self, f):
        self.busy_orbits = self.busy_overlay = self.globe_busy = False
        self.bg_error(f)

    # ------------------------------------------------------------ list
    def _row(self, key, icon, title, mag, l2, l3, eye):
        C = AstroList.cell
        row = [{"key": key},
               MultiContentEntryPixmapAlphaBlend(pos=(sc(6), sc(10)), size=(sc(76), sc(76)),
                                                 png=_pix(icon), flags=PIX_FLAGS),
               C(96, 610, title, 0, COL_ACC, h=36, y=2),
               C(710, 110, mag, 1, COL_DIM, RT_HALIGN_RIGHT, h=36, y=2),
               C(96, 780, l2, 1, COL_FG, h=28, y=38),
               C(96, 780, l3, 1, COL_DIM, h=28, y=64)]
        if eye is not None:
            row.append(MultiContentEntryPixmapAlphaBlend(pos=(sc(886), sc(30)), size=(sc(52), sc(32)),
                                                         png=_pix("%s/images/eye_%s.png" % (PLUGIN_PATH, "green" if eye else "red")),
                                                         flags=PIX_FLAGS))
        return row

    def build_list(self):
        d = A.day_number(self.ts)
        img = "%s/images/planets/%%s.png" % PLUGIN_PATH
        rows = []
        lat, lon = lat_lon()

        def now_pos(body):
            try:
                p = A.position(body, self.ts, lat, lon)
            except Exception:
                return ""
            return u"  \u00b7  " + _("alt %.2f°  az %.2f°") % (p["alt"], p["az"])

        def km(x):
            return "{:,}".format(int(round(x))).replace(",", ".")
        for b in ("Mercury", "Venus", "Earth", "Moon", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune"):
            t = self.tonight.get(b)
            if b == "Earth":
                er = A.heliocentric("Earth", d)[1]
                rows.append(self._row("Earth", img % "earth", _("Earth - you are here"), "",
                                      _("%s  %.2f°, %.2f°") % (cfg.city.value, lat, lon),
                                      _("%s km from the Sun (%.5f AU)  -  light %.2f min") % (km(er * AU_KM), er, er * 8.317), None))
                continue
            if b == "Moon":
                ml = A.moon_ecliptic(d)
                ph = A.moon_phase(d)
                l2 = (_("Rise %s  Set %s  -  best %s %d° %s") % (hm(t["rise"]), hm(t["set"]), hm(t["best_time"]),
                                                                 t["best_alt"], _(A.compass(t["best_az"])))) if t else ""
                rows.append(self._row("Earth", img % "moon", body_name("Moon").upper() + now_pos("Moon"),
                                      _("mag %.1f") % A.magnitude("Moon", d), l2,
                                      _("%s km from Earth  -  %.1f%% lit  -  %s") % (
                                          km(ml[2] * 6378.14), ph["illum"] * 100, _(A.moon_phase_name(ph["age_deg"]))),
                                      t["visible"] if t else None))
                continue
            r = self.pos[b]["r"]
            dist = A.geo_ecliptic(b, d)[2]
            el = A.elongation(b, d)
            if t:
                if t["visible"]:
                    l2 = _("Rise %s  Set %s  -  visible %s-%s, best %s %d° %s") % (
                        hm(t["rise"]), hm(t["set"]), hm(t["vis_from"]), hm(t["vis_to"]),
                        hm(t["best_time"]), t["best_alt"], _(A.compass(t["best_az"])))
                else:
                    l2 = _("Rise %s  Set %s  -  not visible tonight") % (hm(t["rise"]), hm(t["set"]))
            else:
                l2 = _("Calculating...")
            l3 = _("%s km from Earth (light %.2f min)  -  %.2f AU from Sun  -  elong. %.1f° %s") % (
                km(dist * AU_KM), dist * 8.317, r, abs(el), _("E") if el > 0 else _("W"))
            rows.append(self._row(b, img % b.lower(), body_name(b).upper() + now_pos(b), _("mag %.1f") % A.magnitude(b, d),
                                  l2, l3, t["visible"] if t else None))
        for el in self.smalls:
            p = self.pos.get("sb:" + el["name"])
            if not p:
                continue
            dwarf = el["a"] > 20 or "Ceres" in el["name"]
            vis = p["mag"] < 9.5 and abs(p["elong"]) > 40
            rows.append(self._row("sb:" + el["name"], img % ("dwarf" if dwarf else "asteroid"),
                                  el["name"] + (_("  (dwarf planet)") if dwarf else _("  (asteroid)")),
                                  _("mag %.1f") % p["mag"],
                                  _("%.2f AU from Sun  -  %.2f AU from Earth  -  elong. %.0f°") % (p["r"], p["delta"], abs(p["elong"])),
                                  (_("Visible with binoculars") if p["mag"] < 9.5 else _("Telescope needed")) if abs(p["elong"]) > 40
                                  else _("Too close to the Sun"), vis))
        from . import solar_draw as SD
        for pr in SD.PROBES:
            p = self.pos.get("pr:" + pr[0])
            rows.append(self._row("pr:" + pr[0], img % "probe", pr[0] + _("  (space probe)"), "",
                                  _("about %.0f AU from the Sun (%.1f light hours)") % (p["r"], p["r"] * 8.317 / 60.0),
                                  _("Approximate position, travelling %.1f AU per year") % pr[5], None))
        first = not getattr(self, "_listed", False)
        idx = self["list"].getSelectedIndex() if self["list"].instance and not first else 2
        self._listed = True
        self._building = True
        try:
            self["list"].setList(rows)
            self["list"].moveToIndex(min(idx, len(rows) - 1))
        finally:
            self._building = False

    # ------------------------------------------------------------ Earth views (INFO)
    def earth_view(self):
        self.earthview = (self.earthview + 1) % 3
        if self.playing:
            self.show_speed()
        self.draw()

    def _em_paint(self, info=None):
        ptr = self.em_loader.getData()
        if ptr is not None and self["em_moon"].instance:
            self["em_moon"].instance.setPixmap(ptr)

    def _eg_paint(self, info=None):
        w = "earth_s" if self.earthview == 1 else "earth_l"
        ptr = self.eg_loader.getData()
        if ptr is not None and self[w].instance:
            self[w].instance.setPixmap(ptr)
            self[w].show()

    def _globe(self, lat, lon, ts, size):
        from . import globe
        path = self._tmp("globe")
        globe.render(lat, lon, ts, path, size)
        return path

    def _globe_done(self, path):
        self.globe_busy = False
        if self.closed() or not self.earthview:
            return
        w = "earth_s" if self.earthview == 1 else "earth_l"
        s = self[w].instance.size()
        self.eg_loader.setPara((s.width(), s.height(), 1, 1, False, 1, "#00000000"))
        self.eg_loader.startDecode(path)

    def draw_earth(self, fast=False):
        d = A.day_number(self.ts)
        lat, lon = lat_lon()
        cx, cy = MAP_X + 430, MAP_Y + 430
        hide = ["orbits", "overlay"] + ["p_" + b.lower() for b in SOL_BODIES] + ["pl_" + b.lower() for b in SOL_BODIES] + \
            ["sb_%d" % i for i in range(10)] + ["sbl_%d" % i for i in range(10)] + ["pr_%d" % i for i in range(3)] + \
            ["prl_%d" % i for i in range(3)]
        for w in hide:
            self[w].hide()
        one = self.earthview == 1
        for w, on in (("em_bg", one), ("earth_s", one), ("earth_l", not one), ("em_moon", one),
                      ("em_moonlab", one), ("em_sun", one)):
            if on:
                self[w].show()
            else:
                self[w].hide()
        self["when"].setText(day_str(self.ts, year=True) + (u"  ▶" if self.playing else ""))
        self["zoomname"].setText(_("Earth-Moon system") if one else _("The whole Earth"))
        mlon, mlat, mdist = A.moon_ecliptic(d)
        slon = A.geo_ecliptic("Sun", d)[0]
        ph = A.moon_phase(d)
        if one:
            mx = cx + 360 * math.cos(math.radians(mlon))
            my = cy - 360 * math.sin(math.radians(mlon))
            self["em_moon"].instance.move(ePoint(sc(mx - 40), sc(my - 40)))
            s = self["em_moon"].instance.size()
            self.em_loader.setPara((s.width(), s.height(), 1, 1, False, 1, "#00000000"))
            self.em_loader.startDecode("%s/images/moon/moon_%02d.jpg" % (PLUGIN_PATH, int(round(ph["age_deg"] / 10.0)) % 36))
            right = mx > cx + 150
            self["em_moonlab"].setText(_("Moon\n%s km") % "{:,}".format(int(mdist * 6378.14)).replace(",", "."))
            self["em_moonlab"].instance.move(ePoint(sc(mx - 304 if right else mx + 46), sc(my - 28)))
            self["em_moonlab"].instance.setHAlign(2 if right else 0)
            sx = cx + 405 * math.cos(math.radians(slon))
            sy = cy - 405 * math.sin(math.radians(slon))
            self["em_sun"].instance.move(ePoint(sc(min(max(sx - 100, 40), 700)), sc(min(max(sy - 15, 120), 940))))
            self["em_sun"].setText(_("☀ Sun this way"))
        if not fast and not self.globe_busy:
            self.globe_busy = True
            dd = defer_cpu(self._globe, lat, lon, self.ts, 300 if one else 430)
            dd.addCallback(self._globe_done)
            dd.addErrback(self._layer_fail)


class AstroHelp(AstroBase):
    def __init__(self, session, title, text):
        AstroBase.__init__(self, session, "AstroDetail", _("Help") + " - " + title)
        self["text"] = ScrollLabel(text)
        self["pic"] = Pixmap()
        self["hint"].setText(_("↑↓ scroll"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
            "ok": self.close, "cancel": self.close, "red": self.close,
            "up": self["text"].pageUp, "down": self["text"].pageDown,
            "left": self["text"].pageUp, "right": self["text"].pageDown}, -1)
        self.onLayoutFinish.append(self.logo)

    def logo(self):
        from Tools.LoadPixmap import LoadPixmap
        if self["pic"].instance:
            self["pic"].instance.setPixmap(LoadPixmap("%s/plugin.png" % PLUGIN_PATH))

    def show_help(self):
        pass


class AstroLog(AstroBase):
    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroDetail", _("AstroSky - debug log"))
        self["text"] = ScrollLabel("")
        self["pic"] = Pixmap()
        self["hint"].setText(LOG_FILE)
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
            "ok": self.close, "cancel": self.close, "red": self.close,
            "up": self["text"].pageUp, "down": self["text"].pageDown}, -1)
        try:
            with open(LOG_FILE) as f:
                lines = f.read().splitlines()[-300:]
            txt = "\n".join(reversed(lines)) or _("The log is empty")
        except Exception:
            txt = _("The log is empty")
        self["text"].setText(txt)


# ================================================================ deep sky (Messier)
def dso_title(o):
    name = _(o["name"]) if o["name"] else _(TYPE_NAME(o["type"]))
    return "M%d  %s" % (o["m"], name)


def TYPE_NAME(t):
    from . import deepsky as D
    return D.TYPE_NAMES.get(t, t)


def dso_text(o):
    from . import deepsky as D
    L = [dso_title(o).upper(), "",
         _("Type: %s  -  constellation: %s") % (_(TYPE_NAME(o["type"])), _(D.CONST_NAMES.get(o["const"], o["const"]))),
         _("Magnitude %.1f  -  apparent size %.0f' (the full Moon is 31')") % (o["mag"], o["size"]),
         _("Catalogue: %s") % o["id"], "",
         _("WHERE TO LOOK"),
         _("Best at %s: %s (%d°), %d° high") % (hm(o["best_t"]), _(A.compass(o["best_az"])), o["best_az"], o["best_alt"]),
         _("Above 20° from %s to %s") % (hm(o["vis_from"]), hm(o["vis_to"])),
         _("Instrument: %s") % _(o["instrument"]), ""]
    if o["type"] in ("G", "Neb", "HII", "RfN", "SNR", "PN"):
        L.append(_("Faint object: it needs a dark sky far from city lights and without the Moon."))
    return "\n".join(L)


class AstroDeepSky(AstroBase):
    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroEvents", _("Deep sky tonight (Messier)"))
        self["list"] = AstroList(item=64)
        self["info"] = Label(_("Calculating..."))
        self.objs = []
        self.filter = 0
        self["key_green"].setText(_("Filter: %s") % _("All"))
        self["hint"].setText(bortle_text())
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "cancel": self.close, "red": self.close, "ok": self.open_obj, "green": self.next_filter}, -1)
        self["list"].onSelectionChanged.append(self.sel)
        self.onLayoutFinish.append(self.start)

    FILTERS = (("all", "All"), ("eye", "Naked eye and binoculars"), ("G", "Galaxies"),
               ("cl", "Star clusters"), ("neb", "Nebulae"))

    def start(self):
        lat, lon = lat_lon()
        self.run_cpu(self._calc, self.done, lat, lon)

    def _calc(self, lat, lon):
        from . import deepsky as D
        return D.tonight(lat, lon, A.night_window(lat, lon))

    def done(self, objs):
        self.objs = objs
        self.fill()

    def next_filter(self):
        self.filter = (self.filter + 1) % len(self.FILTERS)
        self["key_green"].setText(_("Filter: %s") % _(self.FILTERS[self.filter][1]))
        self.fill()

    def fill(self):
        k = self.FILTERS[self.filter][0]
        groups = {"G": ("G",), "cl": ("OCl", "GCl", "*Ass"), "neb": ("Neb", "HII", "Cl+N", "SNR", "RfN", "PN")}
        C = AstroList.cell
        rows = []
        lim = instrument_limit()
        for o in self.objs:
            if k == "eye" and o["instrument"] not in ("naked eye", "binoculars"):
                continue
            if k in groups and o["type"] not in groups[k]:
                continue
            ok = o["mag"] <= lim
            rows.append([o, C(0, 560, dso_title(o), 0, (COL_ACC if o["mag"] < 6 else COL_FG) if ok else COL_DIM, h=64),
                         C(570, 420, _(TYPE_NAME(o["type"])), 1, COL_DIM, h=64),
                         C(1000, 420, "%s  %d° %s" % (hm(o["best_t"]), o["best_alt"], _(A.compass(o["best_az"]))), 0, COL_OK, h=64),
                         C(1430, 350, ("mag %.1f  -  %s" % (o["mag"], _(o["instrument"]))) if ok else
                           ("mag %.1f  -  %s" % (o["mag"], _("sky too bright"))), 1, COL_DIM, RT_HALIGN_RIGHT, h=64)])
        self["list"].setList(rows)
        self.sel()

    def sel(self):
        cur = self["list"].getCurrent()
        if cur:
            o = cur[0]
            self["info"].setText(dso_text(o).split("\n\n", 1)[1].replace("\n\n", "\n"))
        else:
            self["info"].setText(_("No objects"))

    def open_obj(self):
        cur = self["list"].getCurrent()
        if cur:
            self.session.open(AstroDSO, cur[0])


class AstroDSO(PicMixin, AstroBase):
    def __init__(self, session, o):
        AstroBase.__init__(self, session, "AstroNewsDetail", dso_title(o))
        self["text"] = ScrollLabel(dso_text(o))
        self["pic"] = Pixmap()
        self["key_yellow"].setText(_("Next photo"))
        self["hint"].setText(_("Photos: NASA Image Library"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
            "cancel": self.close, "red": self.close, "ok": self.close, "yellow": self.next_photo,
            "up": self["text"].pageUp, "down": self["text"].pageDown}, -1)
        self.o = o
        self.photos = []
        self.idx = 0
        self.init_pic()
        self.onLayoutFinish.append(self.start)

    def start(self):
        q = "Messier %d" % self.o["m"]
        self.run_bg(S.nasa_images, self._photos, q)

    def _photos(self, res):
        if not res and self.o["name"]:
            self.run_bg(S.nasa_images, self._photos2, self.o["name"])
            return
        self._photos2(res)

    def _photos2(self, res):
        self.photos = res
        self.show_photo()

    def show_photo(self):
        if not self.photos:
            return
        p = self.photos[self.idx % len(self.photos)]
        self["hint"].setText(u"%s (%d/%d)" % (p["title"][:60], self.idx % len(self.photos) + 1, len(self.photos)))
        self.run_bg(self._dl, self.show_pic, p)

    def _dl(self, p):
        return nasa_photo(p, "dso")

    def next_photo(self):
        self.idx += 1
        self.show_photo()


# ================================================================ eclipses
def eclipse_text(e):
    L = [u"%s  -  %s" % (_(e["kind"]).upper(), _(e["sub"])), day_str(e["time"], year=True), ""]
    lat, lon = lat_lon()
    if e["solar"]:
        l = e.get("local")
        if l:
            L += [_("VISIBLE FROM %s") % cfg.city.value.upper(),
                  _("Type here: %s") % _(l["kind"]),
                  _("Begins %s  -  maximum %s  -  ends %s") % (hm(l["start"]), hm(l["t"]), hm(l["end"])),
                  _("Magnitude %.2f: %d%% of the Sun's disc covered") % (l["mag"], round(l["obsc"] * 100)),
                  _("At maximum the Sun is %d° high, towards %s") % (l["sun_alt"], _(A.compass(l["sun_az"]))), "",
                  _("NEVER look at the Sun without certified eclipse glasses or a solar filter!")]
        else:
            L.append(_("Not visible from %s.") % cfg.city.value)
        L += ["", _("Globe: the Earth at maximum eclipse. A solar eclipse can only be seen from the day side.")]
    else:
        alt = e.get("moon_alt", -90)
        if alt > 0:
            L.append(_("VISIBLE FROM %s: the Moon is %d° high at maximum.") % (cfg.city.value.upper(), alt))
        else:
            L.append(_("Not visible from %s: the Moon is below the horizon at maximum.") % cfg.city.value)
        L.append(_("A lunar eclipse is safe to watch with the naked eye."))
        if e["sub"] == "total":
            L.append(_("During totality the Moon turns copper red."))
        elif e["sub"] == "penumbral":
            L.append(_("Penumbral: only a slight darkening of the Moon, hard to notice."))
        L += ["", _("Globe: the Earth at maximum eclipse. A lunar eclipse can be seen from the whole night side.")]
    L += ["", _("Times and magnitudes are approximate (a few minutes).")]
    return "\n".join(L)


class AstroEclipses(RemindMixin, AstroBase):
    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroEvents", _("Eclipses"))
        self["list"] = AstroList(item=64)
        self["info"] = Label(_("Calculating..."))
        self["hint"].setText(_("next 5 years  •  OK details"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "cancel": self.close, "red": self.close, "ok": self.open_ecl, "blue": self.toggle_remind}, -1)
        self["list"].onSelectionChanged.append(self.sel)
        self.remind_setup()
        self.onLayoutFinish.append(self.start)

    def start(self):
        lat, lon = lat_lon()
        self.run_cpu(self._calc, self.done, lat, lon)

    def _calc(self, lat, lon):
        from . import eclipses as X
        return [X.local(e, lat, lon) for e in X.find(time.time() - 86400, 5)]

    def done(self, evs):
        C = AstroList.cell
        rows = []
        for e in evs:
            vis = bool(e.get("local")) if e["solar"] else e.get("moon_alt", -1) > 0
            rows.append([e, C(0, 320, day_str(e["time"], year=True, clock=False), 1, COL_DIM, h=64),
                         C(330, 700, u"%s %s  -  %s" % (EV.ICONS["eclipse"], _(e["kind"]), _(e["sub"])), 0,
                           COL_ACC if vis else COL_FG, h=64),
                         C(1040, 740, _("visible from here") if vis else _("not visible from here"), 1,
                           COL_OK if vis else COL_DIM, RT_HALIGN_RIGHT, h=64)])
        self["list"].setList(rows)
        self.sel()

    def sel(self):
        cur = self["list"].getCurrent()
        if cur:
            self["info"].setText(eclipse_text(cur[0]).split("\n\n")[1].split("\n\n")[0])

    def remind_info(self, e):
        t = e["local"]["t"] if e["solar"] and e.get("local") else e["time"]
        return "ecl%d" % int(e["time"]), t, u"%s  %s" % (day_hm(t), (_("Solar eclipse") if e["solar"] else _("Lunar eclipse")))

    def open_ecl(self):
        cur = self["list"].getCurrent()
        if cur:
            self.session.open(AstroEclipse, cur[0])


class AstroEclipse(PicMixin, AstroBase):
    def __init__(self, session, e):
        AstroBase.__init__(self, session, "AstroNewsDetail", u"%s - %s" % (_(e["kind"]), day_str(e["time"], year=True, clock=False)))
        self["text"] = ScrollLabel(eclipse_text(e))
        self["pic"] = Pixmap()
        self["hint"].setText(_("↑↓ scroll"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
            "cancel": self.close, "red": self.close, "ok": self.close,
            "up": self["text"].pageUp, "down": self["text"].pageDown}, -1)
        self.e = e
        self.init_pic()
        self.onLayoutFinish.append(self.start)

    def start(self):
        lat, lon = lat_lon()
        t = self.e["local"]["t"] if self.e["solar"] and self.e.get("local") else self.e["time"]
        self.run_cpu(self._globe, self.show_pic, lat, lon, t)

    def _globe(self, lat, lon, t):
        from . import globe
        if not os.path.isdir("/tmp/AstroSky"):
            os.makedirs("/tmp/AstroSky")
        path = "/tmp/AstroSky/eclipse_globe.png"
        globe.render(lat, lon, t, path, 300)
        return path


# ================================================================ about
class AstroAbout(AstroBase):
    def __init__(self, session):
        from . import __version__
        AstroBase.__init__(self, session, "AstroAbout", _("About AstroSky"))
        self["logo"] = Pixmap()
        self["version"] = Label("AstroSky  v%s" % __version__)
        self["tagline"] = Label(_("Tonight's sky, planets, events, satellites, eclipses,\nspace weather and astronomy news"))
        self["coffee"] = Label(u"☕  " + _("Do you like AstroSky? Buy me a coffee"))
        self["qr_paypal"] = Pixmap()
        self["qr_kofi"] = Pixmap()
        self["lbl_paypal"] = Label("PayPal")
        self["lbl_kofi"] = Label("Ko-fi")
        self["thanks"] = Label(_("Scan a QR code with your phone camera.\nThank you for supporting free plugins for Enigma2!"))
        self["credits"] = ScrollLabel("\n".join([
            _("AUTHOR"),
            "Lululla  -  github.com/Belfagor2005  -  github.com/OwnerPlugins",
            "",
            _("CALCULATIONS (everything runs on the receiver)"),
            _("Sun, Moon and planets: algorithms of Paul Schlyter and Jean Meeus"),
            _("Satellites: SGP4 by Brandon Rhodes (MIT licence)"),
            _("Messier catalogue: OpenNGC by Mattia Verga (CC-BY-SA 4.0)"),
            _("Stars and constellations: d3-celestial by Olaf Frohn (BSD), HYG database by David Nash (CC BY-SA)"),
            "",
            _("ONLINE DATA"),
            "NOAA SWPC  -  " + _("space weather, aurora"),
            "NASA SDO / ESA-NASA SOHO  -  " + _("live Sun images"),
            "NASA NeoWs, NASA Image Library  -  " + _("asteroids, photos"),
            "JPL Small-Body Database  -  " + _("asteroids and dwarf planets"),
            "CelesTrak  -  " + _("satellite orbits"),
            "Open-Meteo, 7Timer!  -  " + _("clouds and seeing"),
            "The Space Devs  -  " + _("rocket launches"),
            "Latest Supernovae (D. Bishop), K. Mukai (NASA GSFC)  -  " + _("supernovae and novae"),
            "NASA, ESA, INAF, ASI, Coelum, Phys.org ...  -  " + _("news"),
            "",
            _("IMAGES"),
            _("Moon phases: NASA Scientific Visualization Studio"),
            _("Planet icons: Astronomy plugin"),
            "",
            _("Press HELP in any screen for its guide."),
        ]))
        self["upd"] = Label("")
        self["key_green"].setText(_("Check for updates"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
            "ok": self.close, "cancel": self.close, "red": self.close,
            "green": self.check, "yellow": self.install,
            "up": self["credits"].pageUp, "down": self["credits"].pageDown}, -1)
        self.busy = False
        self.step = ""
        self._step_t = start_timer(self._show_step, 300)
        self._step_t.stop()
        self.onClose.append(self._step_t.stop)
        self.onLayoutFinish.append(self._start_check)

    # ------------------------------------------------------------ updates (GitHub)
    def _start_check(self):
        from . import updater as U
        info = U.STATE["info"]
        if info and time.time() - info.get("checked", 0) < 3600:
            self._show_info(info)
        else:
            self.check()

    def check(self):
        from . import updater as U
        if self.busy:
            return
        self.busy = True
        self["key_yellow"].setText("")
        self["upd"].setText(_("Checking for updates on GitHub..."))
        d = deferToThread(U.check)
        d.addCallback(self._checked)
        d.addErrback(self._check_failed)

    def _checked(self, info):
        self.busy = False
        if not self.closed():
            self._show_info(info)

    def _check_failed(self, failure):
        self.busy = False
        if not self.closed():
            self["upd"].setText(_("Update check failed: %s\nGREEN: try again.") % failure.getErrorMessage()[:120])

    def _show_info(self, info):
        from . import __version__
        if info.get("newer"):
            rows = [_("NEW VERSION %s AVAILABLE  (installed: %s)") % (info["version"], __version__)]
            rows += [u"\u2022  %s" % c for c in info.get("changes", [])[:4]]
            rows.append(_("YELLOW: install now"))
            self["key_yellow"].setText(_("Install %s") % info["version"])
        else:
            rows = [_("You have the latest version (%s).") % __version__,
                    _("Checked on %s.") % time.strftime("%d/%m %H:%M", time.localtime(info.get("checked", 0))),
                    _("AstroSky checks GitHub by itself once a day (Setup).")]
            self["key_yellow"].setText("")
        self["upd"].setText(u"\n".join(rows))

    def install(self):
        from . import updater as U
        info = U.STATE["info"]
        if self.busy or not info or not info.get("newer"):
            return
        self.session.openWithCallback(self._confirmed, MessageBox,
                                      _("Install AstroSky %s?\nThe GUI restarts at the end.") % info["version"],
                                      MessageBox.TYPE_YESNO)

    def _confirmed(self, yes):
        from . import updater as U
        if not yes or self.closed():
            return
        self.busy = True
        self.step = _("Preparing the update...")
        self._step_t.start(300, False)
        d = deferToThread(U.install, U.STATE["info"]["version"], self._progress)
        d.addCallback(self._installed)
        d.addErrback(self._install_failed)

    def _progress(self, text):
        self.step = text  # from the thread: the timer shows it

    def _show_step(self):
        if not self.closed():
            self["upd"].setText(self.step)

    def _installed(self, version):
        self.busy = False
        self._step_t.stop()
        if self.closed():
            return
        self["upd"].setText(_("Version %s installed.") % version)
        self["key_yellow"].setText("")
        self.session.openWithCallback(self._restart, MessageBox,
                                      _("AstroSky %s installed.\nRestart the GUI now?") % version, MessageBox.TYPE_YESNO)

    def _restart(self, yes):
        if yes:
            from Screens.Standby import TryQuitMainloop
            self.session.open(TryQuitMainloop, 3)

    def _install_failed(self, failure):
        self.busy = False
        self._step_t.stop()
        log("update failed: %s" % failure.getErrorMessage())
        if not self.closed():
            self["upd"].setText(_("Update failed: %s\nThe installed plugin was not touched.") % failure.getErrorMessage()[:120])


# ================================================================ observing: sky quality, instrument
def bortle():
    """Bortle class in use: chosen in the setup or detected from the light-pollution atlas."""
    if cfg.bortle.value != "auto":
        return int(cfg.bortle.value)
    return cfg.bortle_detected.value or 5


def bortle_text():
    from . import observing as O
    b = bortle()
    return _("Sky: Bortle %d (%s), naked-eye limit mag %.1f") % (b, _(O.BORTLE_NAMES[b]), O.BORTLE_NELM[b])


def instrument_limit():
    from . import observing as O
    return O.limiting_magnitude(cfg.instrument.value, bortle(), cfg.aperture.value)


def detect_bortle(lat, lon):
    from . import observing as O
    art = S.light_pollution(lat, lon)
    return O.bortle_from_sqm(O.sqm_from_artificial(art)), O.sqm_from_artificial(art)


INSTRUMENT_NAMES = {"eye": "naked eye", "binoculars": "binoculars", "telescope": "telescope"}


# ================================================================ plan of the evening
class AstroPlanner(AstroBase):
    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroEvents", _("Plan of the evening"))
        self["list"] = AstroList(item=64)
        self["info"] = Label(_("Preparing your evening..."))
        self["key_green"].setText(_("Instrument: %s") % _(INSTRUMENT_NAMES[cfg.instrument.value]))
        self["key_yellow"].setText(_("From now"))
        self["hint"].setText(bortle_text())
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "cancel": self.close, "red": self.close, "ok": self.open_item,
            "green": self.next_instrument, "yellow": self.toggle_start}, -1)
        self["list"].onSelectionChanged.append(self.sel)
        self.from_now = False
        self.onLayoutFinish.append(self.start)

    def next_instrument(self):
        order = ["eye", "binoculars", "telescope"]
        cfg.instrument.value = order[(order.index(cfg.instrument.value) + 1) % 3]
        cfg.instrument.save()
        self["key_green"].setText(_("Instrument: %s") % _(INSTRUMENT_NAMES[cfg.instrument.value]))
        self.start()

    def toggle_start(self):
        self.from_now = not self.from_now
        self["key_yellow"].setText(_("From sunset") if self.from_now else _("From now"))
        self.start()

    def start(self):
        lat, lon = lat_lon()
        self["info"].setText(_("Preparing your evening..."))
        self.run_cpu(self._calc, self.done, lat, lon, cfg.instrument.value, bortle(), cfg.aperture.value,
                     time.time() if self.from_now else None)

    def _calc(self, lat, lon, instrument, bt, aperture, start):
        from . import deepsky as D
        from . import observing as O
        sky = A.sky_tonight(lat, lon, float(cfg.min_alt.value))
        dsos = D.tonight(lat, lon, sky["night"])
        try:
            passes = compute_passes(lat, lon, 1)
        except Exception:
            passes = []
        evs = EV.upcoming(lat, lon, 2)
        return O.plan(lat, lon, sky, dsos, passes, evs, instrument, bt, aperture, start=start)

    def done(self, items):
        C = AstroList.cell
        rows = []
        for t, kind, obj, where, c in items:
            if kind == "planet":
                title, col = body_name(obj), COL_ACC
            elif kind == "dso":
                title, col = dso_title(obj), COL_FG
            elif kind == "sat":
                title, col = _("%s passes over") % obj.name, COL_OK
                where = (obj.max_alt, obj.max_az)
            else:
                title, col = ev_title(obj), 0xc8a0ff
            w = ("%d° %s" % (where[0], _(A.compass(where[1])))) if where else ""
            icon = {"planet": u"☉", "dso": u"✦", "sat": u"✈", "event": u"★"}.get(kind, "")
            rows.append([(t, kind, obj, where), C(0, 130, hm(t), 0, COL_DIM, h=64), C(140, 50, icon, 0, col, h=64),
                         C(200, 900, title, 0, col, h=64), C(1110, 300, w, 1, COL_OK, h=64),
                         C(1420, 360, self.note(kind, obj), 1, COL_DIM, RT_HALIGN_RIGHT, h=64)])
        self["list"].setList(rows)
        if not rows:
            self["info"].setText(_("Nothing high enough tonight with this instrument."))
        self.sel()

    def note(self, kind, obj):
        if kind == "dso":
            return u"mag %.1f  %s" % (obj["mag"], _(obj["instrument"]))
        if kind == "sat":
            return u"mag %.1f" % obj.mag
        if kind == "planet":
            return _("naked eye") if obj in ("Moon", "Venus", "Jupiter", "Mars", "Saturn", "Mercury") else _("binoculars")
        return ""

    def sel(self):
        cur = self["list"].getCurrent()
        if not cur:
            return
        t, kind, obj, where = cur[0]
        if kind == "dso":
            self["info"].setText(dso_text(obj).split("\n\n", 1)[1].replace("\n\n", "\n"))
        elif kind == "sat":
            self["info"].setText(pass_text(obj))
        elif kind == "planet":
            self["info"].setText(where_to_look(body_name(obj), where[0], where[1]) + "\n" +
                                 _(FACTS.get(obj, "")))
        else:
            self["info"].setText(u"%s\n%s" % (ev_title(obj), ev_text(obj)))

    def open_item(self):
        cur = self["list"].getCurrent()
        if cur and cur[0][1] == "dso":
            self.session.open(AstroDSO, cur[0][2])


# ================================================================ comets
class AstroComets(AstroBase):
    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroEvents", _("Bright comets"))
        self["list"] = AstroList(item=64)
        self["info"] = Label(_("Loading comet orbits from the Minor Planet Center..."))
        self["hint"].setText(_("brighter than magnitude 12  •  OK photos"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "cancel": self.close, "red": self.close, "ok": self.open_item}, -1)
        self["list"].onSelectionChanged.append(self.sel)
        self.onLayoutFinish.append(self.start)

    def start(self):
        self.run_bg(S.comet_elements, self._got)

    def _got(self, txt):
        lat, lon = lat_lon()
        self.run_cpu(self._calc, self.done, txt, lat, lon)

    def _calc(self, txt, lat, lon):
        from . import comets as CM
        night = A.night_window(lat, lon)
        res = CM.bright(CM.parse(txt))
        for c in res:
            c["best"] = CM.tonight(c, lat, lon, night)
        return res

    def done(self, res):
        C = AstroList.cell
        lim = instrument_limit()
        rows = []
        for c in res:
            b = c["best"]
            vis = b and b[1] > 15 and c["mag"] <= lim + 1
            where = (u"%s  %d° %s" % (hm(b[0]), b[1], _(A.compass(b[2])))) if b and b[1] > 0 else _("below the horizon")
            rows.append([c, C(0, 640, c["name"], 0, COL_ACC if vis else COL_FG, h=64),
                         C(650, 200, "mag %.1f" % c["mag"], 0, COL_OK if c["mag"] < 6 else COL_FG, h=64),
                         C(860, 500, where, 1, COL_OK if vis else COL_DIM, h=64),
                         C(1370, 410, _("%.2f AU from Earth") % c["delta"], 1, COL_DIM, RT_HALIGN_RIGHT, h=64)])
        self["list"].setList(rows)
        if not rows:
            self["info"].setText(_("No comet brighter than magnitude 12 at the moment."))
        self.sel()

    def sel(self):
        cur = self["list"].getCurrent()
        if not cur:
            return
        c = cur[0]
        inst = "naked eye" if c["mag"] < 5 else ("binoculars" if c["mag"] < 8 else
                                                ("small telescope" if c["mag"] < 10.5 else "telescope 150 mm+"))
        dt = (c["tp"] - time.time()) / 86400.0
        peri = _("perihelion in %d days") % dt if dt > 0 else _("perihelion %d days ago") % -dt
        self["info"].setText("\n".join([
            u"%s  -  %s" % (c["name"], peri),
            _("Magnitude %.1f (comet brightness forecasts are uncertain)  -  instrument: %s") % (c["mag"], _(inst)),
            _("%.2f AU from the Sun, %.2f AU from Earth, %.0f° from the Sun") % (c["r"], c["delta"], abs(c["elong"])),
            bortle_text()]))

    def open_item(self):
        cur = self["list"].getCurrent()
        if cur:
            c = cur[0]
            self.session.open(AstroPhotoSearch, c["name"], c["name"].split("(")[-1].strip(") ") or c["name"])


class AstroPhotoSearch(PicMixin, AstroBase):
    """Generic NASA photo viewer for a search word."""

    def __init__(self, session, title, query):
        AstroBase.__init__(self, session, "AstroNewsDetail", title)
        self["text"] = ScrollLabel(_("Searching NASA photos: %s...") % query)
        self["pic"] = Pixmap()
        self["key_yellow"].setText(_("Next photo"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
            "cancel": self.close, "red": self.close, "ok": self.close, "yellow": self.next_photo,
            "up": self["text"].pageUp, "down": self["text"].pageDown}, -1)
        self.query = query
        self.photos = []
        self.idx = 0
        self.init_pic()
        self.onLayoutFinish.append(self.start)

    def start(self):
        self.run_bg(S.nasa_images, self._photos, self.query)

    def _photos(self, res):
        self.photos = res
        if not res:
            self["text"].setText(_("No photos found"))
        self.show_photo()

    def show_photo(self):
        if not self.photos:
            return
        p = self.photos[self.idx % len(self.photos)]
        self["text"].setText(u"%s\n%s\n\n%s" % (p["title"], p["date"], p["text"]))
        self["hint"].setText(u"NASA (%d/%d)" % (self.idx % len(self.photos) + 1, len(self.photos)))
        self.run_bg(nasa_photo, self.show_pic, p, "srch")

    def next_photo(self):
        self.idx += 1
        self.show_photo()


# ================================================================ telescope
class AstroTelescope(ConfigListScreen, AstroBase):
    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroTelescope", _("My instrument"))
        self["status"] = Label(_("Eyepieces: focal lengths in mm separated by commas, e.g. 25, 10, 6"))
        self["info"] = ScrollLabel("")
        self["key_green"].setText(_("Save"))
        self["key_red"].setText(_("Cancel"))
        lst = [getConfigListEntry(_("Instrument used for the suggestions"), cfg.instrument),
               getConfigListEntry(_("Telescope aperture (mm)"), cfg.aperture),
               getConfigListEntry(_("Telescope focal length (mm)"), cfg.focal),
               getConfigListEntry(_("Eyepieces (mm)"), cfg.eyepieces),
               getConfigListEntry(_("Eyepiece apparent field (°)"), cfg.afov),
               getConfigListEntry(_("Binoculars"), cfg.binocular),
               getConfigListEntry(_("Sky quality (Bortle)"), cfg.bortle)]
        ConfigListScreen.__init__(self, lst, session=session)
        self["setupActions"] = ActionMap(["SetupActions", "ColorActions"], {
            "cancel": self.cancel, "red": self.cancel, "green": self.save, "save": self.save}, -2)
        self._t = start_timer(self.update, 700)
        self.onLayoutFinish.append(self.update)

    def update(self):
        from . import observing as O
        try:
            eps = O.parse_eyepieces(cfg.eyepieces.value)
            t = O.telescope(cfg.aperture.value, cfg.focal.value, eps, float(cfg.afov.value))
        except Exception:
            return
        L = [_("TELESCOPE %d mm  f/%.1f") % (t["D"], t["fratio"]),
             _("Collects %.0f times more light than the eye") % t["light"],
             _("Faintest star: about magnitude %.1f") % t["lim_mag"],
             _("Resolving power: %.1f arcseconds") % t["dawes"],
             _("Useful magnification: from %.0fx to %.0fx") % (t["min_mag"], t["max_mag"]), ""]
        for e in t["eps"]:
            warn = ""
            if e["mag"] > t["max_mag"]:
                warn = _("  (too high: blurry image)")
            elif e["pupil"] > 7:
                warn = _("  (exit pupil larger than the eye)")
            L.append(_("Eyepiece %g mm: %.0fx, field %.2f° (%.0f'), exit pupil %.1f mm%s") % (
                e["fl"], e["mag"], e["fov"], e["fov"] * 60, e["pupil"], warn))
        if t["eps"]:
            wide = t["eps"][0]
            L += ["", _("With the %g mm eyepiece the full Moon (0.5°) %s.") % (
                wide["fl"], _("fits in the field") if wide["fov"] > 0.55 else _("does not fit in the field"))]
        try:
            m, d = cfg.binocular.value.lower().split("x")
            L += ["", _("BINOCULARS %sx%s: field about %.1f°, faintest star about magnitude %.1f") % (
                m.strip(), d.strip(), 52.0 / float(m), 2.7 + 5 * __import__("math").log10(float(d)) - 1.0)]
        except Exception:
            pass
        L += ["", bortle_text(),
              _("With the instrument chosen above you can look for objects down to magnitude %.1f.") % instrument_limit()]
        self["info"].setText("\n".join(L))

    def save(self):
        for x in self["config"].list:
            x[1].save()
        configfile.save()
        self.close(True)

    def cancel(self):
        for x in self["config"].list:
            x[1].cancel()
        self.close(False)


# ================================================================ launches and space history
def countdown(ts):
    d = ts - time.time()
    sign = "T-" if d >= 0 else "T+"
    d = abs(d)
    days, rem = divmod(int(d), 86400)
    h, rem = divmod(rem, 3600)
    m, s = divmod(rem, 60)
    return (u"%s %dd %02d:%02d:%02d" if days else u"%s%s%02d:%02d:%02d") % ((sign, days, h, m, s) if days else (sign, "", h, m, s))


class AstroLaunches(RemindMixin, AstroBase):
    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroNews", _("Rocket launches"))
        self["list"] = AstroList(font=28, small=22, item=60)
        self["info"] = Label(_("Loading..."))
        self["key_yellow"].setText(_("Today in space history"))
        self["hint"].setText(_("OK details  •  data: The Space Devs"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "cancel": self.close, "red": self.close, "ok": self.open_item, "yellow": self.history,
            "blue": self.toggle_remind}, -1)
        self["list"].onSelectionChanged.append(self.sel)
        self.remind_setup()
        self._t = start_timer(self.sel, 1000)
        self.onLayoutFinish.append(self.start)

    def start(self):
        self.run_bg(S.launches_detailed, self.done)

    def done(self, items):
        self.launch_items = items
        C = AstroList.cell
        self["list"].setList([[it, C(0, 1080, it["name"], 0, COL_ACC if it["net"] - time.time() < 86400 else COL_FG, h=60),
                               C(1090, 690, day_str(it["net"], year=True) if it["net"] else "", 1, COL_DIM,
                                 RT_HALIGN_RIGHT, h=60)] for it in items])
        self.sel()

    def sel(self):
        if self.closed():
            return
        cur = self["list"].getCurrent()
        if not cur:
            return
        it = cur[0]
        self["info"].setText("\n".join(x for x in [
            u"%s   %s" % (countdown(it["net"]) if it["net"] else "", it["status"]),
            u"%s  -  %s" % (it["provider"], it["rocket"]),
            u"%s, %s" % (it["pad"], it["location"]),
            (_("Orbit: %s") % it["orbit"]) if it["orbit"] else "",
            it["mission"][:300]] if x))

    def open_item(self):
        cur = self["list"].getCurrent()
        if cur:
            it = cur[0]
            item = {"title": it["name"], "date": day_str(it["net"], year=True) if it["net"] else "",
                    "text": u"%s\n%s - %s\n%s, %s\n%s\n\n%s" % (it["status"], it["provider"], it["rocket"], it["pad"],
                                                              it["location"], it["orbit"], it["mission"]),
                    "link": it["video"], "image": it["image"]}
            self.session.open(AstroNewsDetail, item)

    def remind_info(self, it):
        if not it.get("net"):
            return None
        return "launch%d" % int(it["net"]), it["net"], u"%s  %s" % (day_hm(it["net"]), it["name"])

    def history(self):
        self.session.open(AstroHistory)


class AstroHistory(AstroBase):
    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroDetail", _("Today in space history") + " - " + day_str(time.time(), clock=False))
        self["text"] = ScrollLabel(_("Loading..."))
        self["pic"] = Pixmap()
        self["hint"].setText(_("source: Wikipedia"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
            "ok": self.close, "cancel": self.close, "red": self.close,
            "up": self["text"].pageUp, "down": self["text"].pageDown}, -1)
        self.onLayoutFinish.append(self.start)

    def start(self):
        try:
            lang = language.getLanguage()[:2] or "it"
        except Exception:
            lang = "it"
        self.run_bg(S.space_history, self.done, lang)

    def done(self, rows):
        if not rows:
            self["text"].setText(_("No space events found for today."))
            return
        self["text"].setText("\n\n".join(u"★ %s  -  %s" % (y, t) for y, t in rows))


# ================================================================ gallery
class AstroGallery(PicMixin, AstroBase):
    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroPhotos", _("Space gallery"))
        self["list"] = AstroList(font=24, small=20, item=60)
        self["pic"] = Pixmap()
        self["status"] = Label("")
        self["key_green"].setText(_("Previous source"))
        self["key_yellow"].setText(_("Next source"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "cancel": self.close, "red": self.close, "ok": self.show_text,
            "green": self.prev_src, "yellow": self.next_src}, -1)
        self.src = 0
        self.init_pic()
        self._t = start_timer(self.load_pic, 600, repeat=False)
        self._t.stop()
        self["list"].onSelectionChanged.append(self.later)
        self.onLayoutFinish.append(self.load)

    def load(self):
        name = S.GALLERIES[self.src][0]
        self["headline"].setText(_("Space gallery") + " - " + name)
        self["status"].setText(_("Loading %s...") % name)
        self["list"].setList([])
        self.run_bg(S.gallery, self.done, self.src)

    def prev_src(self):
        self.src = (self.src - 1) % len(S.GALLERIES)
        self.load()

    def next_src(self):
        self.src = (self.src + 1) % len(S.GALLERIES)
        self.load()

    def done(self, res):
        name, items = res
        C = AstroList.cell
        self["list"].setList([[it, C(10, 540, it["title"], 0, h=40, y=0), C(10, 540, it["date"], 1, COL_DIM, h=22, y=38)]
                              for it in items])
        if not items:
            self["status"].setText(_("No pictures"))
        self.later()

    def later(self):
        self._t.start(500, True)

    def load_pic(self):
        cur = self["list"].getCurrent()
        if not cur or self.closed():
            return
        it = cur[0]
        self["status"].setText(it["title"][:110])
        name = "gal_%d.jpg" % (abs(hash(it["image"])) % 100000)
        self.run_bg(S.download_image, self.show_pic, it["image"], name, 7 * 86400)

    def show_text(self):
        cur = self["list"].getCurrent()
        if cur:
            it = cur[0]
            self.session.open(AstroNewsDetail, {"title": it["title"], "date": it["date"], "text": it["text"],
                                                "link": "", "image": it["image"]})


# ================================================================ Moon map
class AstroMoonMap(AstroBase):
    def __init__(self, session):
        from . import moonmap as MM
        AstroBase.__init__(self, session, "AstroMoonMap", _("Moon map"))
        self["moon"] = Pixmap()
        self["shadow"] = Pixmap()
        for i in range(32):
            self["md_%d" % i] = Label("")
            self["mf_%d" % i] = Label(MM.FEATURES[i][0] if i < len(MM.FEATURES) else "")
        self["text"] = ScrollLabel("")
        self["key_green"].setText(_("Today"))
        self["key_yellow"].setText(_("- 1 day"))
        self["key_blue"].setText(_("+ 1 day"))
        self["hint"].setText(_("yellow = best near the terminator"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
            "cancel": self.close, "red": self.close, "ok": self.close, "green": self.today,
            "yellow": self.back, "blue": self.fwd, "left": self.back, "right": self.fwd,
            "up": self["text"].pageUp, "down": self["text"].pageDown}, -1)
        self.loader = ePicLoad()
        self._cb = self._paint
        try:
            self.loader.PictureData.get().append(self._cb)
        except AttributeError:
            self._conn = self.loader.PictureData.connect(self._cb)
        self.ts = time.time()
        self.onLayoutFinish.append(self.draw)

    def _paint(self, info=None):
        ptr = self.loader.getData()
        if ptr is not None and self["shadow"].instance:
            self["shadow"].instance.setPixmap(ptr)
            self["shadow"].show()

    def today(self):
        self.ts = time.time()
        self.draw()

    def back(self):
        self.ts -= 86400
        self.draw()

    def fwd(self):
        self.ts += 86400
        self.draw()

    def _shadow(self, age):
        from . import moonmap as MM
        if not os.path.isdir("/tmp/AstroSky"):
            os.makedirs("/tmp/AstroSky")
        path = "/tmp/AstroSky/moonshadow_%d.png" % int(age)
        if not os.path.exists(path):
            MM.render_shadow(path, age, 320)
        return path

    def _shadow_done(self, path):
        s = self["shadow"].instance.size()
        self.loader.setPara((s.width(), s.height(), 1, 1, False, 1, "#00000000"))
        self.loader.startDecode(path)

    def draw(self):
        from . import moonmap as MM
        ph = A.moon_phase(A.day_number(self.ts))
        age = ph["age_deg"]
        self.run_cpu(self._shadow, self._shadow_done, round(age))
        k = 860.0 / MM.IMG
        lit_names, near_names = [], []
        for i, (name, la, lo, kind) in enumerate(MM.FEATURES[:32]):
            x, y = MM.xy(la, lo)
            lit, near = MM.feature_state(lo, age)
            col = 0xffcc66 if near else (0x88ee99 if lit else 0x8a8aa0)
            dot, lab = self["md_%d" % i], self["mf_%d" % i]
            if dot.instance is None:
                continue
            dot.instance.move(ePoint(sc(60 + x * k - 4), sc(120 + y * k - 4)))
            dot.instance.setBackgroundColor(gRGB(col))
            right = x * k > 700
            lab.instance.move(ePoint(sc(60 + x * k - 236 if right else 60 + x * k + 8), sc(120 + y * k - 12)))
            lab.instance.setHAlign(2 if right else 0)
            lab.instance.setForegroundColor(gRGB(col))
            lab.setText(_(name))
            (near_names if near else (lit_names if lit else [])).append(_(name))
        L = [day_str(self.ts, year=True, clock=False).upper(),
             _("Moon: %s, %d%% lit, %.1f days") % (_(A.moon_phase_name(age)), round(ph["illum"] * 100), ph["age_days"]), "",
             _("BEST TONIGHT (near the terminator, long shadows):"), ", ".join(near_names) or "-", "",
             _("Also lit:"), ", ".join(lit_names) or "-", "",
             _("Craters and mountains are most spectacular near the terminator, the line between day and night."),
             _("At full Moon there are no shadows: the bright ray systems of Tycho and Copernicus stand out."),
             _("North is up, as seen with the naked eye or binoculars. Telescopes may flip the image.")]
        self["text"].setText("\n".join(L))


# ================================================================ satellites
_PASS_CACHE = {}


def compute_passes(lat, lon, days=3):
    """Passes of all satellites; cached for 3 hours per place and length."""
    key = (round(lat, 2), round(lon, 2), days)
    hit = _PASS_CACHE.get(key)
    if hit and time.time() - hit[0] < 3 * 3600:
        now = time.time()
        return [p for p in hit[1] if p.set > now]
    res = _compute_passes(lat, lon, days)
    _PASS_CACHE[key] = (time.time(), res)
    return list(res)


def my_sats():
    """Satellites added by the user: [(catnr, name)]."""
    out = []
    for part in cfg.sat_extra.value.split(";"):
        num, _sep, name = part.partition(":")
        if num.strip().isdigit():
            out.append((int(num), name.strip() or num.strip()))
    return out


def _compute_passes(lat, lon, days=3):
    from . import satellites as SA
    out = []
    todo = [(name, catnr, std, None, "") for catnr, name, std in SA.SATS]
    todo += [(name, catnr, 4.0, None, "") for catnr, name in my_sats() if catnr not in [x[0] for x in SA.SATS]]
    if cfg.sat_starlink.value:
        try:
            todo += [(name, 0, 4.5, (l1, l2), _("train of %d satellites") % n) for name, l1, l2, n in S.starlink_trains()]
        except Exception as e:
            log("starlink: %r" % e)
    for name, catnr, std, tle, note in todo:
        try:
            l1, l2 = tle or S.tle(catnr)
            for p in SA.passes(l1, l2, lat, lon, days, std):
                p.name, p.catnr, p.note = name, catnr, note
                out.append(p)
        except Exception as e:
            log("passes %s: %r" % (name, e))
        time.sleep(0)
    out.sort(key=lambda p: p.rise)
    return out


def pass_text(p):
    if p.visible:
        a, b = p.vis_from, p.vis_to
        return _("%s: look %s at %s, it climbs to %d° in the %s at %s, disappears %s at %s. Magnitude %.1f%s") % (
            p.name, _(A.compass(a[2])), hm(a[0]), p.max_alt, _(A.compass(p.max_az)), hm(p.max_t),
            _(A.compass(b[2])), hm(b[0]), p.mag,
            _(" - brighter than Jupiter!") if p.mag < -2.2 else (_(" - as bright as a bright star") if p.mag < 1 else ""))
    return _("%s passes over at %s (max %d°), but it cannot be seen: daylight or Earth's shadow.") % (
        p.name, hm(p.max_t), p.max_alt)


def pass_info(p):
    t = pass_text(p)
    if getattr(p, "note", ""):
        t += u"\n" + p.note + u"  -  " + _("a line of bright dots moving one after the other")
    return t


class AstroSat(RemindMixin, AstroBase):
    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroEvents", _("Satellites: visible passes"))
        self["list"] = AstroList(item=64)
        self["info"] = Label(_("Calculating passes (ISS, Tiangong, Hubble)..."))
        self.only_visible = True
        self.passes = []
        self["key_green"].setText(_("All passes"))
        self["key_yellow"].setText(_("ISS now"))
        self["hint"].setText(_("next 3 days  •  MENU more satellites"))
        self["menu_actions"] = ActionMap(["MenuActions"], {"menu": self.sat_menu}, -1)
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "cancel": self.close, "red": self.close, "ok": self.close,
            "green": self.toggle, "yellow": self.iss_now, "blue": self.toggle_remind}, -1)
        self["list"].onSelectionChanged.append(self.sel)
        self.remind_setup()
        self.onLayoutFinish.append(self.start)

    def start(self):
        lat, lon = lat_lon()
        self.run_cpu(compute_passes, self.done, lat, lon, 3)

    def done(self, res):
        self.passes = res
        self.fill()

    def toggle(self):
        self.only_visible = not self.only_visible
        self["key_green"].setText(_("All passes") if self.only_visible else _("Only visible"))
        self.fill()

    def fill(self):
        C = AstroList.cell
        rows = []
        for p in self.passes:
            if self.only_visible and not p.visible:
                continue
            col = COL_OK if p.visible else COL_DIM
            rows.append([p, C(0, 300, day_str(p.rise), 1, COL_DIM, h=64),
                         C(310, 330, p.name, 0, COL_ACC if p.visible else COL_FG, h=64),
                         C(650, 700, _("%s %s → max %d° %s → %s %s") % (
                             hm(p.rise), _(A.compass(p.rise_az)), p.max_alt, _(A.compass(p.max_az)),
                             _(A.compass(p.set_az)), hm(p.set)), 0, col, h=64),
                         C(1360, 420, (_("visible, mag %.1f") % p.mag) if p.visible else _("not visible"),
                           1, col, RT_HALIGN_RIGHT, h=64)])
        self["list"].setList(rows)
        if not rows:
            self["info"].setText(_("No visible passes in the next 3 days. GREEN shows all passes."))
        self.sel()

    def sel(self):
        cur = self["list"].getCurrent()
        if cur:
            self["info"].setText(pass_info(cur[0]))

    # ---------------------------------------------------- more satellites
    def sat_menu(self):
        items = [(_("Add a satellite (search by name or NORAD number)"), "add")]
        items += [(_("Remove: %s") % name, "del:%d" % num) for num, name in my_sats()]
        items.append(((_("Starlink trains: shown") if cfg.sat_starlink.value else _("Starlink trains: hidden")), "starlink"))
        self.session.openWithCallback(self._sat_menu, ChoiceBox, title=_("More satellites"), list=items)

    def _sat_menu(self, choice):
        if not choice:
            return
        k = choice[1]
        if k == "add":
            self.session.openWithCallback(self._search, VirtualKeyBoard, title=_("Satellite name or NORAD number"), text="")
        elif k == "starlink":
            cfg.sat_starlink.value = not cfg.sat_starlink.value
            cfg.sat_starlink.save()
            self.recompute()
        elif k.startswith("del:"):
            num = int(k[4:])
            cfg.sat_extra.value = ";".join("%d:%s" % (n, nm) for n, nm in my_sats() if n != num)
            cfg.sat_extra.save()
            self.recompute()

    def _search(self, text):
        if text and text.strip():
            self["info"].setText(_("Searching CelesTrak..."))
            self.run_bg(S.sat_search, self._found, text.strip())

    def _found(self, res):
        if not res:
            self["info"].setText(_("No satellite found."))
            return
        self.session.openWithCallback(self._add, ChoiceBox, title=_("Choose the satellite"),
                                      list=[(u"%s  (%d)" % (n, c), (c, n)) for n, c in res])

    def _add(self, choice):
        if not choice:
            return
        num, name = choice[1]
        mine = [x for x in my_sats() if x[0] != num] + [(num, name.replace(";", " ").replace(":", " "))]
        cfg.sat_extra.value = ";".join("%d:%s" % x for x in mine[-12:])
        cfg.sat_extra.save()
        self.recompute()

    def recompute(self):
        _PASS_CACHE.clear()
        configfile.save()
        self["info"].setText(_("Calculating passes..."))
        lat, lon = lat_lon()
        self.run_cpu(compute_passes, self.done, lat, lon, 3)

    def remind_info(self, p):
        if not hasattr(p, "rise"):
            return None
        t = p.vis_from[0] if p.visible else p.rise
        return "sat%s%d" % (p.name, int(p.rise)), t, pass_info(p)

    def iss_now(self):
        self.run_bg(self._iss, self._iss_done)

    def _iss(self):
        from . import satellites as SA
        from .sgp4lib.model import Satrec
        l1, l2 = S.tle(25544)
        return SA.subpoint(Satrec.twoline2rv(l1, l2), time.time())

    def _iss_done(self, sp):
        if sp:
            self["info"].setText(_("The ISS is now over latitude %.1f°, longitude %.1f°, at %.0f km altitude, "
                                   "travelling at about 27,600 km/h.") % sp)


# ================================================================ background alerts
class AstroAlerts(object):
    """Pop-ups while watching TV: ISS passes, geomagnetic storms, tonight's events."""

    def __init__(self, session):
        self.session = session
        self.passes = []
        self.passes_ts = 0
        self.done = set()
        self.kp_ts = time.time()
        self.started = time.time()
        self.timer = start_timer(self.check, 60000)

    def popup(self, key, text):
        if key in self.done:
            return
        self.done.add(key)
        try:
            from Tools import Notifications
            Notifications.AddPopup(text=u"AstroSky\n" + text, type=MessageBox.TYPE_INFO, timeout=20, id="AstroSky")
        except Exception:
            log("popup", tb=True)

    def check(self):
        self.reminders()
        if not cfg.alerts.value:
            return
        now = time.time()
        if now - self.started < 300:
            return  # let the receiver finish booting first
        lat, lon = lat_lon()
        if now - self.passes_ts > 6 * 3600:
            self.passes_ts = now
            d = defer_cpu(compute_passes, lat, lon, 2)
            d.addCallback(self._passes)
            d.addErrback(lambda f: log("alerts passes: %s" % f.getErrorMessage()))
        lead = int(cfg.alert_min.value) * 60
        if cfg.alert_iss.value:
            for p in self.passes:
                if p.visible and p.catnr and 0 < p.vis_from[0] - now <= lead:
                    self.popup("pass%d" % int(p.rise), _("In %d minutes: %s") % (
                        round((p.vis_from[0] - now) / 60.0), pass_text(p)))
        if (cfg.alert_kp.value or cfg.alert_aurora.value) and now - self.kp_ts > 1800:
            self.kp_ts = now
            if cfg.alert_kp.value:
                d = deferToThread(S.kp_now)
                d.addCallback(self._kp)
                d.addErrback(lambda f: None)
            if cfg.alert_aurora.value and A.position("Sun", now, lat, lon)["alt"] < -10:
                d2 = deferToThread(S.aurora, lat, lon)
                d2.addCallback(self._aurora, lat)
                d2.addErrback(lambda f: None)
        lt = time.localtime(now)
        if cfg.alert_events.value and lt.tm_hour == int(cfg.alert_hour.value):
            key = "ev%s" % time.strftime("%Y%m%d", lt)
            if cfg.alert_trans.value and "tr" + key not in self.done:
                self.done.add("tr" + key)
                d3 = deferToThread(S.transients)
                d3.addCallback(self._transients)
                d3.addErrback(lambda f: None)
            if key not in self.done:
                d = defer_cpu(EV.upcoming, lat, lon, 1)
                d.addCallback(self._events, key)
                d.addErrback(lambda f: None)

    def _passes(self, res):
        self.passes = res

    def reminders(self):
        from . import reminders as RM
        try:
            for r in RM.due(int(cfg.remind_min.value) * 60):
                mins = max(0, int(round((r["ts"] - time.time()) / 60.0)))
                self.popup("rem" + r["key"], (_("Reminder - in %d minutes:") % mins) + "\n" + r["text"])
        except Exception:
            log("reminders", tb=True)

    def _kp(self, kp):
        if kp is not None and kp >= 5:
            self.popup("kp%s" % time.strftime("%Y%m%d%H"), _("Geomagnetic storm: Kp %.1f. %s") % (kp, _(S.kp_label(kp))))

    def _aurora(self, a, lat):
        from . import forecast as F
        if not a or a["view"] < 10:
            return
        self.popup("aur%s" % time.strftime("%Y%m%d%H"), F.aurora_text(a, lat, _))

    def _transients(self, items):
        import json
        path = "/etc/enigma2/AstroSky_seen.json"
        try:
            with open(path) as f:
                seen = set(json.load(f))
        except Exception:
            seen = set()
        now = time.time()
        new = [o for o in items if o.get("first") and now - o["first"] < 10 * 86400 and o["name"] not in seen
               and o["mag"] <= (12.5 if o["kind"] == "sn" else 9.5)]
        if not new:
            return
        txt = [(_("Nova %s, magnitude %.1f") if o["kind"] == "nova" else _("Supernova %s, magnitude %.1f")) % (o["name"], o["mag"])
               for o in new[:4]]
        self.popup("trans" + new[0]["name"], _("New in the sky (MENU > Novae and supernovae):") + "\n" + "\n".join(txt))
        try:
            with open(path, "w") as f:
                json.dump(sorted(seen | set(o["name"] for o in new))[-200:], f)
        except Exception:
            pass

    def _events(self, evs, key):
        items = [ev_title(e) for e in evs if e["type"] in ("meteor", "eclipse", "opp", "conj", "season", "apsis")]
        if items:
            self.popup(key, _("Tonight in the sky:") + "\n★ " + "\n★ ".join(items[:6]))
        else:
            self.done.add(key)


ALERTS = []


def sessionstart(reason, session=None, **kwargs):
    if reason == 0:
        register_web()  # OpenWebif builds its pages at its own session start, after this
    if reason == 0 and session is not None and not ALERTS:
        try:
            ALERTS.append(AstroAlerts(session))
        except Exception:
            log("alerts start", tb=True)
    if reason == 0 and session is not None and not _UPD["timer"]:
        _UPD["timer"] = start_timer(_auto_update_check, 120 * 1000, repeat=False)


# ================================================================ daily update check
_UPD = {"timer": None, "notified": None}


def _auto_update_check():
    from . import updater as U
    _UPD["timer"].start(24 * 3600 * 1000, True)  # again tomorrow
    if not cfg.update_check.value:
        return
    d = deferToThread(U.check)
    d.addCallback(_auto_update_result)
    d.addErrback(lambda f: log("update check: %s" % f.getErrorMessage()))


def _auto_update_result(info):
    if not info or not info.get("newer") or _UPD["notified"] == info["version"]:
        return
    _UPD["notified"] = info["version"]
    try:
        from Tools import Notifications
        Notifications.AddPopup(text=_("AstroSky %s is available.\nOpen AstroSky, press INFO and then YELLOW to install it.") % info["version"],
                               type=MessageBox.TYPE_INFO, timeout=15, id="AstroSkyUpdate")
    except Exception:
        log("update notice", tb=True)


# ================================================================ body detail
FACTS = {
    "Moon": "Earth's only natural satellite. Mean distance 384,400 km, diameter 3,474 km. Best observed near the terminator, around first and last quarter.",
    "Mercury": "Closest planet to the Sun. Only visible low in twilight, near greatest elongation.",
    "Venus": "The brightest planet. Shows phases like the Moon in a small telescope.",
    "Mars": "The red planet. Its apparent size changes a lot: best around opposition.",
    "Jupiter": "Largest planet. Even binoculars show the four Galilean moons; a telescope shows cloud belts and the Great Red Spot.",
    "Saturn": "The ringed planet. Rings visible at 30x; Titan visible as a star nearby.",
    "Uranus": "Ice giant at the edge of naked-eye visibility (mag ~5.7). Binoculars show it as a star.",
    "Neptune": "Outermost planet, mag ~7.8: needs binoculars or a telescope and a finder chart.",
}


MOON_NAMES = (_("Io"), _("Europa"), _("Ganymede"), _("Callisto"))
APP_DIAM = {"Mercury": 6.74, "Venus": 16.92, "Mars": 9.36, "Jupiter": 196.94, "Saturn": 165.6,
            "Uranus": 70.48, "Neptune": 68.3}  # arcseconds at 1 AU


def planet_details(b, lat, lon):
    """Telescope section of the detail page: apparent size and, for Jupiter, Saturn and Mars, what is on the disc."""
    from . import planetdetail as PD
    body = b["body"]
    if body not in APP_DIAM:
        return []
    now = time.time()
    L = ["", _("THROUGH THE TELESCOPE"),
         _("Apparent size: %.1f\" (arcseconds)") % (APP_DIAM[body] / b["dist"])]

    def dark_and_up(t):
        return A.position("Sun", t, lat, lon)["alt"] < -6 and A.position(body, t, lat, lon)["alt"] > 8

    if body == "Jupiter":
        j = PD.jupiter(now)
        for name, X, Y, front in j["moons"]:
            if X * X + Y * Y < 1.0:
                where = _("in front of the disc") if front else _("hidden behind Jupiter")
            else:
                where = _("%.1f Jupiter radii %s") % (abs(X), _("east") if X > 0 else _("west"))
            L.append(u"%s:  %s" % (_(name), where))
        L.append(_("Central meridian (System II): %.0f°  -  Great Red Spot at %.0f°") % (j["cm2"], PD.grs_longitude(now)))
        grs = [hm(t) for t in PD.grs_transits(now, now + 16 * 3600) if dark_and_up(t)]
        L.append(_("Great Red Spot in the middle of the disc: %s") % (", ".join(grs) if grs else _("not visible tonight")))
        evs = [(t, n, k) for t, n, k in PD.jupiter_events(now, now + 16 * 3600) if dark_and_up(t)]
        names = {"transit_start": _("%s starts crossing the disc"), "transit_end": _("%s leaves the disc"),
                 "disappears": _("%s disappears behind Jupiter"), "reappears": _("%s reappears from behind Jupiter")}
        L.append(_("Moon events visible tonight:") if evs else _("No moon events visible tonight."))
        L += [u"  %s  %s" % (hm(t), names[k] % _(n)) for t, n, k in evs[:10]]
    elif body == "Saturn":
        B = PD.saturn_rings(now)
        L.append(_("Rings tilted %.1f° towards us, %s face visible") % (abs(B), _("north") if B > 0 else _("south")))
        L.append(_("Rings almost edge-on: they look like a thin line.") if abs(B) < 4 else
                 _("Rings well open: Cassini division visible with 100 mm or more.") if abs(B) > 15 else
                 _("Rings partly open."))
    elif body == "Mars":
        cm, de = PD.mars_cm(now)
        L.append(_("Central meridian now: %.0f°  (sub-Earth latitude %+.0f°)") % (cm, de))
        L.append(_("The meridian moves 14.6° per hour: the same face comes back about 40 minutes later each night."))
    return L


class AstroDetail(AstroBase):
    def __init__(self, session, body, sky):
        AstroBase.__init__(self, session, "AstroPlanet", body_name(body["body"]))
        self["text"] = ScrollLabel("")
        self["hint"].setText(_("↑↓ scroll"))
        self["pic"] = Pixmap()
        self.body = body["body"]
        self.onLayoutFinish.append(self.load_pic)
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
            "ok": self.close, "cancel": self.close, "red": self.close,
            "up": self["text"].pageUp, "down": self["text"].pageDown,
            "left": self["text"].pageUp, "right": self["text"].pageDown}, -1)
        b = body
        lat, lon = lat_lon()
        now = A.position(b["body"], time.time(), lat, lon)
        au = b["body"] != "Moon"
        dist = ("%.3f AU  (%.0f million km)" % (b["dist"], b["dist"] * 149.6)) if au else \
            ("%.0f km" % (b["dist"] * 6378.14))
        ra_h = b["ra"] / 15.0
        L = [
            _("WHERE TO LOOK"),
            where_to_look(_("Now"), now["alt"], now["az"]),
            where_to_look(_("At best time %s") % hm(b["best_time"]), b["best_alt"], b["best_az"]) if b["visible"] else _("Not well placed tonight"),
            _("Tip: a fist at arm's length covers about 10° of sky."),
            "",
            _("Rise:        %s") % hm(b["rise"]),
            _("Transit:     %s") % hm(b["transit"]),
            _("Set:         %s") % hm(b["set"]),
            _("Best view:   %s at %.0f° %s") % (hm(b["best_time"]), b["best_alt"], _(A.compass(b["best_az"]))),
            "",
            _("Magnitude:   %.1f") % b["mag"],
            _("Illuminated: %d%%") % round(b["illum"] * 100),
            _("Distance:    %s") % dist,
            _("Elongation:  %.1f° %s") % (abs(b["elong"]), _("east (evening)") if b["elong"] > 0 else _("west (morning)")),
            _("RA / Dec:    %02dh %02dm  /  %+.1f°") % (int(ra_h), (ra_h % 1) * 60, b["dec"]),
            _("Constellation (approx.): %s") % b["constellation"],
            "",
            _(FACTS.get(b["body"], "")),
        ]
        try:
            L[-2:-2] = planet_details(b, lat, lon)
        except Exception:
            log("planet details", tb=True)
        self["text"].setText("\n".join(L))
        self["jdisc"] = Pixmap()
        self["jaxis"] = Label("")
        for i in range(4):
            self["jm_%d" % i] = Label("")
        self.onLayoutFinish.append(self.draw_moons)

    def draw_moons(self):
        from . import planetdetail as PD
        ws = [self["jm_%d" % i] for i in range(4)]
        if self.body != "Jupiter":
            for w in ws + [self["jdisc"], self["jaxis"]]:
                w.hide()
            return
        cx, cy, k = 810, 925, 27.0  # FHD skin coordinates, 27 px per Jupiter radius
        for w, (name, X, Y, front) in zip(ws, PD.jupiter(time.time())["moons"]):
            w.setText(u"\u25cf\n" + _(name))
            if w.instance:
                w.instance.move(ePoint(sc(cx - X * k - 60), sc(cy - Y * k - 16)))
        path = "%s/images/planets/jupiter.png" % PLUGIN_PATH
        if os.path.exists(path) and self["jdisc"].instance:
            from Tools.LoadPixmap import LoadPixmap
            self["jdisc"].instance.setPixmap(LoadPixmap(path))
        self["jaxis"].setText(_("Galilean moons now  (East on the left, as in the sky; a telescope may flip the view)"))

    def load_pic(self):
        path = "%s/images/planets/%s.png" % (PLUGIN_PATH, self.body.lower())
        if os.path.exists(path) and self["pic"].instance:
            from Tools.LoadPixmap import LoadPixmap
            self["pic"].instance.setPixmap(LoadPixmap(path))
            self["pic"].show()


# ================================================================ observing forecast
class AstroForecast(AstroBase):
    """The next three nights hour by hour: clouds, seeing, transparency, Moon, and the aurora chance."""

    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroEvents", _("Observing forecast"))
        self["list"] = AstroList(font=27, small=23, item=64)
        self["info"] = Label(_("Loading the forecast (Open-Meteo, 7Timer)..."))
        self["hint"].setText(_("next 3 nights  •  score 0-10"))
        self["key_green"].setText(_("Best night"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "cancel": self.close, "red": self.close, "ok": self.best_night, "green": self.best_night}, -1)
        self["list"].onSelectionChanged.append(self.sel)
        self.res = []
        self.aur = None
        self.onLayoutFinish.append(self.start)

    def start(self):
        lat, lon = lat_lon()
        self.run_bg(self._fetch, self._got, lat, lon)

    @staticmethod
    def _fetch(lat, lon):
        meteo = S.sky_conditions(lat, lon)
        see = []
        if cfg.use_7timer.value:
            try:
                see = S.seeing_7timer(lat, lon)
            except Exception as e:
                log("forecast 7timer: %s" % e)
        aur = None
        try:
            aur = S.aurora(lat, lon)
        except Exception as e:
            log("forecast aurora: %s" % e)
        return meteo, see, aur

    def _got(self, r):
        meteo, see, self.aur = r
        lat, lon = lat_lon()
        from . import forecast as F
        self.run_cpu(F.nights, self.done, lat, lon, meteo, see, 3)

    @staticmethod
    def stars(score):
        n = int(round((score or 0) / 2.0))
        return u"\u2605" * n + u"\u2606" * (5 - n)

    def night_name(self, k, night):
        return (_("Tonight"), _("Tomorrow night"), _("In two nights"))[k] + u"  " + day_str(night["noon"], year=False, clock=False)

    def done(self, res):
        from . import forecast as F
        C = AstroList.cell
        self.res = res
        rows = []
        for k, n in enumerate(res):
            sc = n["score"]
            col = COL_OK if (sc or 0) >= 6 else (COL_ACC if (sc or 0) >= 3.5 else COL_WARN)
            dark = n.get("dark")
            rows.append([("night", k), C(0, 760, self.night_name(k, n["night"]).upper(), 0, COL_ACC, h=64),
                         C(770, 520, (_("dark %s - %s") % (hm(dark[0]), hm(dark[1]))) if dark else _("no dark sky"), 1, COL_DIM, h=64),
                         C(1300, 480, (u"%s  %.1f/10" % (self.stars(sc), sc)) if sc is not None else _("no data"), 0, col,
                           RT_HALIGN_RIGHT, h=64)])
            for h in n["hours"]:
                hs = h["score"]
                hc = COL_OK if (hs or 0) >= 6 else (COL_FG if (hs or 0) >= 3.5 else COL_DIM)
                cl = (_("clouds %d%%") % h["cloud"]) if h.get("cloud") is not None else _("clouds ?")
                parts = []
                if h.get("cloud") is not None:
                    parts.append(_("low %d  mid %d  high %d") % (h["low"], h["mid"], h["high"]))
                if h.get("seeing"):
                    parts.append(_("seeing %s") % F.SEEING.get(h["seeing"], "?"))
                if h.get("transp"):
                    parts.append(_("transp. %d/8") % h["transp"])
                moon = (_("Moon %d° (%d%%)") % (h["moon_alt"], round(h["moon_illum"] * 100))) if h["moon_alt"] > 0 else _("no Moon")
                rows.append([("hour", k, h), C(30, 110, hm(h["ts"]), 0, hc, h=64),
                             C(150, 230, cl, 0, hc, h=64),
                             C(390, 800, u"  \u2022  ".join(parts), 1, COL_DIM, h=64),
                             C(1200, 330, moon, 1, COL_DIM, h=64),
                             C(1540, 240, (u"%.1f" % hs) if hs is not None else "-", 0, hc, RT_HALIGN_RIGHT, h=64)])
        self["list"].setList(rows)
        self.sel()

    def summary(self, k):
        n = self.res[k]
        lat, lon = lat_lon()
        from . import forecast as F
        L = [self.night_name(k, n["night"])]
        if n["best"]:
            L.append(_("Best hours: %s - %s") % (hm(n["best"][0]), hm(n["best"][1])))
        elif n["score"] is not None:
            L.append(_("No good hours: cloudy or bright Moon."))
        hrs = [h for h in n["hours"] if h.get("temp") is not None]
        if hrs:
            L.append(_("Temperature %.0f to %.0f °C, humidity up to %d%%") % (
                min(h["temp"] for h in hrs), max(h["temp"] for h in hrs), max(h["hum"] for h in hrs)))
        if k == 0:
            L.append(F.aurora_text(self.aur, lat, _))
        return L

    def sel(self):
        cur = self["list"].getCurrent()
        if not cur or not self.res:
            return
        key = cur[0]
        if key[0] == "night":
            self["info"].setText("\n".join(self.summary(key[1])))
            return
        k, h = key[1], key[2]
        from . import forecast as F
        L = [u"%s  %s" % (self.night_name(k, self.res[k]["night"]), hm(h["ts"]))]
        if h.get("cloud") is not None:
            L.append(_("Clouds %d%% (low %d%%, mid %d%%, high %d%%), humidity %d%%, %.0f °C") % (
                h["cloud"], h["low"], h["mid"], h["high"], h["hum"], h["temp"]))
        if h.get("seeing"):
            L.append(_("Seeing %s (%d/8), transparency %d/8  -  1 is the best") % (
                F.SEEING.get(h["seeing"], "?"), h["seeing"], h.get("transp") or 0))
        L.append(_("Moon %d%% lit, %d° high") % (round(h["moon_illum"] * 100), h["moon_alt"]) if h["moon_alt"] > 0
                 else _("Moon below the horizon: dark sky"))
        self["info"].setText("\n".join(L))

    def best_night(self):
        if not self.res:
            return
        sc = [(n["score"] or -1, k) for k, n in enumerate(self.res)]
        k = max(sc)[1]
        for i, row in enumerate(self["list"].list):
            if row[0] == ("night", k):
                self["list"].moveToIndex(i)
                break

# ================================================================ novae and supernovae
def transient_instrument(mag):
    return (_("naked eye") if mag < 5.5 else _("binoculars") if mag < 8.5 else
            _("small telescope") if mag < 11.5 else _("telescope 200 mm+") if mag < 14 else _("large telescope / camera"))


class AstroTransients(AstroBase):
    """Bright supernovae in other galaxies and recent novae in our Galaxy."""

    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroEvents", _("Novae and supernovae"))
        self["list"] = AstroList(item=64)
        self["info"] = Label(_("Loading the lists of supernovae and novae..."))
        self["hint"].setText(_("brightest first  •  data: Latest Supernovae, K. Mukai (NASA)"))
        self["key_green"].setText(_("Only visible"))
        self.only_vis = False
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "cancel": self.close, "red": self.close, "ok": self.close, "green": self.toggle}, -1)
        self["list"].onSelectionChanged.append(self.sel)
        self.onLayoutFinish.append(self.start)

    def start(self):
        self.run_bg(S.transients, self._got)

    def _got(self, items):
        lat, lon = lat_lon()
        self.run_cpu(self._calc, self.done, items, lat, lon)

    @staticmethod
    def _calc(items, lat, lon):
        from . import transients as T
        night = A.night_window(lat, lon)
        for o in items:
            o["best"] = T.tonight(o, lat, lon, night)
        return items

    def toggle(self):
        self.only_vis = not self.only_vis
        self["key_green"].setText(_("Show all") if self.only_vis else _("Only visible"))
        self.fill()

    def done(self, items):
        self.trans_items = [o for o in items if o["kind"] == "nova"] + [o for o in items if o["kind"] == "sn"]
        self.fill()

    def fill(self):
        C = AstroList.cell
        rows = []
        for o in getattr(self, "trans_items", []):
            b = o.get("best")
            vis = bool(b and b[1] > 15)
            if self.only_vis and not vis:
                continue
            new = o.get("first") and time.time() - o["first"] < 7 * 86400
            title = (u"\u2605 " if new else u"") + (_("Nova %s") % o["name"] if o["kind"] == "nova" else u"SN %s" % o["name"])
            where = (u"%s  %d° %s" % (hm(b[0]), b[1], _(A.compass(b[2])))) if b and b[1] > 0 else _("below the horizon")
            mag = ((_("peak %.1f") if o["kind"] == "nova" else u"mag %.1f") % o["mag"]) if o["mag"] < 90 else ""
            rows.append([o, C(0, 560, title, 0, COL_ACC if vis else COL_FG, h=64),
                         C(570, 330, (o["host"] or _("our Galaxy")), 1, COL_DIM, h=64),
                         C(910, 210, mag, 0, COL_OK if o["mag"] < 9 else COL_FG, h=64),
                         C(1130, 650, where, 1, COL_OK if vis else COL_DIM, RT_HALIGN_RIGHT, h=64)])
        self["list"].setList(rows)
        if not rows:
            self["info"].setText(_("No bright supernova or recent nova at the moment (or the lists could not be loaded: see the log)."))
        self.sel()

    def sel(self):
        cur = self["list"].getCurrent()
        if not cur:
            return
        o = cur[0]
        ra_h = o["ra"] / 15.0
        L = []
        if o["kind"] == "sn":
            L.append(_("Supernova type %s in the galaxy %s: a star that exploded, millions of light years away.") % (o["type"], o["host"]))
            L.append(_("Magnitude %.1f%s, maximum %.1f  -  discovered %s") % (
                o["mag"], _(" (old measure)") if o.get("old") else "", o.get("max_mag", o["mag"]),
                day_str(o["first"], year=True, clock=False) if o.get("first") else "?"))
        else:
            L.append(_("Nova in our Galaxy: a white dwarf that suddenly brightened. It fades in days or weeks."))
            L.append(_("Peak magnitude %.1f  -  discovered %s") % (o["mag"], day_str(o["first"], year=True, clock=False)))
        L.append(_("RA %02dh %02dm  Dec %+.1f°  -  instrument: %s") % (int(ra_h), (ra_h % 1) * 60, o["dec"], transient_instrument(o["mag"])))
        self["info"].setText("\n".join(L))

# ================================================================ events
class AstroEvents(RemindMixin, AstroBase):
    FILTERS = (("all", "All"), ("moon", "Moon phases"), ("planets", "Planets"),
               ("meteor", "Meteor showers"), ("eclipse", "Eclipses & seasons"))

    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroEvents", _("AstroSky - Sky events"))
        self["list"] = AstroList(item=64)
        self["info"] = Label(_("Calculating..."))
        self.flt = 0
        self.events = []
        self["key_green"].setText(_("Filter: %s") % _("All"))
        self["hint"].setText(_("next %s days") % cfg.event_days.value)
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "cancel": self.close, "red": self.close, "ok": self.open_day, "green": self.next_filter,
            "blue": self.toggle_remind}, -1)
        self.remind_setup()
        self["list"].onSelectionChanged.append(self.sel)
        lat, lon = lat_lon()
        self.onLayoutFinish.append(self.start)

    def start(self):
        lat, lon = lat_lon()
        self.run_cpu(EV.upcoming, self.done, lat, lon, int(cfg.event_days.value))

    def done(self, evs):
        self.events = evs
        self.show_events()

    def next_filter(self):
        self.flt = (self.flt + 1) % len(self.FILTERS)
        self["key_green"].setText(_("Filter: %s") % _(self.FILTERS[self.flt][1]))
        self.show_events()

    def show_events(self):
        key = self.FILTERS[self.flt][0]
        groups = {"planets": ("conj", "opp", "elong", "occ", "quad"), "eclipse": ("eclipse", "season")}
        C = AstroList.cell
        rows = []
        for e in self.events:
            if key != "all" and e["type"] not in groups.get(key, (key,)):
                continue
            col = COL_ACC if e["type"] in ("meteor", "eclipse", "opp") else COL_FG
            rows.append([e,
                         C(0, 380, day_hm(e["time"]), 1, COL_DIM, h=64),
                         C(390, 60, EV.ICONS.get(e["type"], ""), 0, col, h=64),
                         C(460, 1320, ev_title(e), 0, col, h=64)])
        self["list"].setList(rows)
        self.sel()

    def remind_info(self, e):
        return "ev%d%s" % (int(e["time"]), e["type"]), e["time"], u"%s  %s" % (day_hm(e["time"]), ev_title(e))

    def open_day(self):
        cur = self["list"].getCurrent()
        if cur:
            lt = time.localtime(cur[0]["time"])
            t0 = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
            self.session.open(AstroDay, t0, None)

    def sel(self):
        cur = self["list"].getCurrent()
        if not cur:
            self["info"].setText(_("No events"))
            return
        e = cur[0]
        days = (e["time"] - time.time()) / 86400.0
        when = _("today") if days < 1 else _("in %d days") % round(days)
        self["info"].setText("%s  (%s)\n%s" % (ev_title(e), when, ev_text(e)))


# ================================================================ space weather
class AstroSpaceWeather(PicMixin, AstroBase):
    IMAGES = (S.LIVE_IMAGES[7], S.LIVE_IMAGES[0], S.LIVE_IMAGES[3], S.LIVE_IMAGES[6])

    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroSpaceWeather", _("AstroSky - Space weather"))
        self["text"] = ScrollLabel(_("Loading data from NOAA SWPC and NASA..."))
        self["pic"] = Pixmap()
        self["piclabel"] = Label("")
        self["status"] = Label("")
        self.img = 0
        self["key_green"].setText(_("Next image"))
        self["hint"].setText(_("↑↓ scroll"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
            "cancel": self.close, "red": self.close, "ok": self.close, "green": self.next_img,
            "up": self["text"].pageUp, "down": self["text"].pageDown}, -1)
        self.init_pic()
        self.onLayoutFinish.append(self.load)

    def load(self):
        self.run_bg(self._fetch, self.done)
        self.load_img()

    def load_img(self):
        title, url = self.IMAGES[self.img]
        self["piclabel"].setText(_("Loading %s...") % title)
        self.run_bg(S.download_image, lambda p: (self.show_pic(p), self["piclabel"].setText(title)),
                    url, "sw_%d.jpg" % self.img)

    def next_img(self):
        self.img = (self.img + 1) % len(self.IMAGES)
        self.load_img()

    def _fetch(self):
        sw = S.space_weather()
        try:
            sw["neo"] = S.near_earth_objects(3)
        except Exception as e:
            sw["neo_err"] = str(e)
        return sw

    def done(self, sw):
        L = []
        if sw.get("kp"):
            t, kp = sw["kp"][-1]
            L.append(_("GEOMAGNETIC ACTIVITY"))
            L.append(_("Kp index now: %.1f  -  %s") % (kp, _(S.kp_label(kp))))
            L.append(_("Last 24h: ") + "  ".join("%.0f" % k for _t, k in sw["kp"]))
        if sw.get("kp_fc"):
            mx = max(k for _t, k in sw["kp_fc"])
            L.append(_("Forecast max next 24h: Kp %.0f  -  %s") % (mx, _(S.kp_label(mx))))
        w = sw.get("wind") or {}
        m = sw.get("mag") or {}
        f = sw.get("f107") or {}
        sp = w.get("proton_speed") or w.get("WindSpeed")
        bz = m.get("bz_gsm") or m.get("Bz")
        if sp or bz:
            L += ["", _("SOLAR WIND")]
            if sp:
                L.append(_("Speed: %s km/s") % sp)
            if bz:
                L.append(_("Bz: %s nT  (negative = favours aurora)") % bz)
        if f.get("flux") or f.get("Flux"):
            L.append(_("Solar flux F10.7: %s sfu") % (f.get("flux") or f.get("Flux")))
        if sw.get("flares"):
            L += ["", _("SOLAR FLARES (last 7 days)")]
            for t, c in reversed(sw["flares"][-8:]):
                L.append("%s   %s" % (str(t)[:16].replace("T", " "), c))
        if sw.get("neo"):
            L += ["", _("NEAR-EARTH ASTEROIDS (next 3 days)")]
            for o in sw["neo"][:12]:
                L.append(_("%s  -  %.1f LD  -  ~%d m  -  %d km/h%s") % (
                    o["name"], o["ld"], o["size"], o["speed"],
                    "  ⚠" if o["hazard"] else ""))
            L.append(_("LD = lunar distance (384,400 km)"))
        errs = [k for k in sw if k.endswith("_err")]
        if errs:
            L += ["", _("Some sources unavailable: %s") % ", ".join(e[:-4] for e in errs)]
        self["text"].setText("\n".join(L))


# ================================================================ news
class AstroNews(AstroBase):
    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroNews", _("AstroSky - News"))
        self["list"] = AstroList(font=30, small=22, item=60)
        self["info"] = Label("")
        self.feed = int(cfg.feed.value) if cfg.feed.value != "all" else len(S.NEWS_FEEDS)
        self.news_items = []
        self["key_green"].setText(_("Previous feed"))
        self["key_yellow"].setText(_("Next feed"))
        self["key_blue"].setText(_("Launches"))
        self["hint"].setText(_("OK read"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "cancel": self.close, "red": self.close, "ok": self.open_item,
            "green": lambda: self.step(-1), "yellow": lambda: self.step(1),
            "blue": self.launches}, -1)
        self["list"].onSelectionChanged.append(self.sel)
        self.onLayoutFinish.append(self.load)

    def step(self, d):
        self.feed = (self.feed + d) % (len(S.NEWS_FEEDS) + 1)
        self.load()

    def load(self):
        if self.feed >= len(S.NEWS_FEEDS):
            self["headline"].setText(_("News - latest from all sources"))
            self["info"].setText(_("Loading all feeds..."))
            self["list"].setList([])
            self.run_bg(S.news_all, self.done)
            return
        name = S.NEWS_FEEDS[self.feed][0]
        self["headline"].setText(_("News - %s") % name)
        self["info"].setText(_("Loading %s...") % name)
        self["list"].setList([])
        self.run_bg(S.news, self.done, self.feed)

    def launches(self):
        self["headline"].setText(_("Upcoming launches"))
        self["info"].setText(_("Loading..."))
        self.run_bg(S.upcoming_launches, lambda it: self.done((_("Launches"), it)))

    def done(self, res):
        name, items = res
        self.news_items = items
        C = AstroList.cell
        self["list"].setList([[it, C(0, 1400, it["title"], 0, COL_FG, h=60),
                               C(1410, 370, it["date"], 1, COL_DIM, RT_HALIGN_RIGHT, h=60)]
                              for it in items])
        self.sel()

    def sel(self):
        cur = self["list"].getCurrent()
        if cur:
            t = cur[0]["text"]
            self["info"].setText(t[:420] + ("..." if len(t) > 420 else ""))
        else:
            self["info"].setText(_("No items"))

    def open_item(self):
        cur = self["list"].getCurrent()
        if cur:
            self.session.open(AstroNewsDetail, cur[0])

    def bg_error(self, failure):
        self["info"].setText(_("Feed not available: %s") % failure.getErrorMessage()[:150])


class AstroNewsDetail(PicMixin, AstroBase):
    def __init__(self, session, item):
        AstroBase.__init__(self, session, "AstroNewsDetail", item["title"][:70])
        self["key_blue"].setText(_("Translate"))
        self["translate"] = ActionMap(["ColorActions"], {"blue": self.translate}, -1)
        self.translated = None
        self["text"] = ScrollLabel("%s\n%s\n\n%s\n\n%s" % (item["title"], item["date"],
                                                           item["text"], item["link"]))
        self["pic"] = Pixmap()
        self["hint"].setText(_("↑↓ scroll"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
            "cancel": self.close, "red": self.close, "ok": self.close,
            "up": self["text"].pageUp, "down": self["text"].pageDown}, -1)
        self.init_pic()
        self.item = item
        self.onLayoutFinish.append(self.start)

    def start(self):
        if cfg.auto_translate.value and self.lang() != "en" and len(self.item.get("text", "")) >= 200:
            self.translate()
        url = self.item.get("image")
        if url:
            self.run_bg(S.download_image, self.show_pic, url,
                        "news_%d.jpg" % (hash(url) & 0xffff), 3600)
        if len(self.item.get("text", "")) < 200 and self.item.get("link"):
            self.run_bg(S.article, self._article, self.item["link"])

    def lang(self):
        try:
            return language.getLanguage()[:2] or "it"
        except Exception:
            return "it"

    def full_text(self):
        return "%s\n%s\n\n%s" % (self.item["title"], self.item["date"], self.item.get("full", self.item["text"]))

    def translate(self):
        if self.translated:
            self["text"].setText(self.full_text() + "\n\n" + self.item["link"])
            self.translated = None
            self["key_blue"].setText(_("Translate"))
            return
        self["key_blue"].setText(_("Translating..."))
        self.run_bg(S.translate, self._translated, self.full_text(), self.lang())

    def _translated(self, txt):
        self.translated = txt
        self["text"].setText(txt + "\n\n" + self.item["link"])
        self["key_blue"].setText(_("Original"))

    def _article(self, res):
        text, img = res
        if text:
            self.item = dict(self.item, full=text)
            self["text"].setText("%s\n%s\n\n%s\n\n%s" % (self.item["title"], self.item["date"],
                                                         text, self.item["link"]))
        if cfg.auto_translate.value and self.lang() != "en":
            self.translate()
        if img and not self.item.get("image"):
            self.run_bg(S.download_image, self.show_pic, img, "news_%d.jpg" % (hash(img) & 0xffff), 3600)

    def bg_error(self, failure):
        print("[AstroSky] news image:", failure.getErrorMessage())


# ================================================================ live images
class AstroPhotos(PicMixin, AstroBase):
    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroPhotos", _("AstroSky - Live images"))
        self["list"] = AstroList(font=26, item=60)
        self["pic"] = Pixmap()
        self["status"] = Label("")
        self["key_green"].setText(_("Reload"))
        self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "cancel": self.close, "red": self.close, "ok": self.load, "green": self.reload}, -1)
        C = AstroList.cell
        self["list"].setList([[(t, u), C(10, 540, t, 0, h=60)] for t, u in S.LIVE_IMAGES])
        self["list"].onSelectionChanged.append(self.later)
        self.init_pic()
        self._t = start_timer(self.load, 600, repeat=False)
        self._t.stop()
        self.ttl = 900
        self.onLayoutFinish.append(self.load)

    def later(self):
        # wait for the user to stop scrolling
        self._t.start(600, True)

    def reload(self):
        self.ttl = 0
        self.load()
        self.ttl = 900

    def load(self):
        cur = self["list"].getCurrent()
        if not cur:
            return
        t, u = cur[0]
        self["status"].setText(_("Loading %s...") % t)
        idx = self["list"].getSelectedIndex()
        self.run_bg(S.download_image, lambda p: (self.show_pic(p), self["status"].setText(t)),
                    u, "live_%d.jpg" % idx, self.ttl)


# ================================================================ setup
class AstroSetup(ConfigListScreen, AstroBase):
    def __init__(self, session):
        AstroBase.__init__(self, session, "AstroSetup", _("AstroSky - Setup"))
        self["status"] = Label(_("YELLOW: search a city.  BLUE: detect position from internet (approximate).\n"
                                 "For a precise position edit latitude/longitude, e.g. from Google Maps "
                                 "(right click on your balcony > copy coordinates).  Decimal degrees: 41.9028"))
        self["key_green"].setText(_("Save"))
        self["key_yellow"].setText(_("Search city"))
        self["key_red"].setText(_("Cancel"))
        self["key_blue"].setText(_("Detect position"))
        lst = [
            getConfigListEntry(_("City name"), cfg.city),
            getConfigListEntry(_("Latitude (N +, S -)"), cfg.latitude),
            getConfigListEntry(_("Longitude (E +, W -)"), cfg.longitude),
            getConfigListEntry(_("Minimum altitude for 'visible'"), cfg.min_alt),
            getConfigListEntry(_("Events: days ahead"), cfg.event_days),
            getConfigListEntry(_("Default news feed"), cfg.feed),
            getConfigListEntry(_("Use 7Timer seeing forecast"), cfg.use_7timer),
            getConfigListEntry(_("Show constellation lines"), cfg.const_lines),
            getConfigListEntry(_("Faint stars in the sky dome (magnitude)"), cfg.star_mag),
            getConfigListEntry(_("Solar system: live refresh"), cfg.solar_live),
            getConfigListEntry(_("Sky quality (Bortle)"), cfg.bortle),
            getConfigListEntry(_("Translate news automatically"), cfg.auto_translate),
            getConfigListEntry(_("Pop-up alerts while watching TV"), cfg.alerts),
            getConfigListEntry(_("  Alert for visible ISS / satellite passes"), cfg.alert_iss),
            getConfigListEntry(_("  Minutes before the pass"), cfg.alert_min),
            getConfigListEntry(_("  Alert for geomagnetic storms (aurora)"), cfg.alert_kp),
            getConfigListEntry(_("  Alert when an aurora may be visible from here"), cfg.alert_aurora),
            getConfigListEntry(_("  Alert for tonight's sky events"), cfg.alert_events),
            getConfigListEntry(_("  Alert for bright new novae and supernovae"), cfg.alert_trans),
            getConfigListEntry(_("  Time of the evening alert"), cfg.alert_hour),
            getConfigListEntry(_("Reminders (BLUE in the lists)"), cfg.remind_min),
            getConfigListEntry(_("Check for updates automatically"), cfg.update_check),
            getConfigListEntry(_("Show in extensions menu (restart GUI)"), cfg.ext_menu),
        ]
        ConfigListScreen.__init__(self, lst, session=session)
        self["setupActions"] = ActionMap(["SetupActions", "ColorActions"], {
            "cancel": self.cancel, "red": self.cancel, "green": self.save,
            "save": self.save, "yellow": self.search, "blue": self.detect}, -2)

    def search(self):
        self.session.openWithCallback(self._query, VirtualKeyBoard, title=_("City"),
                                      text=cfg.city.value)

    def detect(self):
        self["status"].setText(_("Detecting position..."))
        self.run_bg(S.ip_locate, self._detected)

    def _detected(self, res):
        city, la, lo, country = res
        self._chosen((None, ("%s, %s" % (city, country), city, la, lo)))

    def _query(self, txt):
        if txt:
            self["status"].setText(_("Searching %s...") % txt)
            self.run_bg(S.geocode, self._results, txt)

    def _results(self, res):
        if not res:
            self["status"].setText(_("No city found"))
            return
        self.session.openWithCallback(self._chosen, ChoiceBox, title=_("Select your location"),
                                      list=[(r[0], r) for r in res])

    def _chosen(self, choice):
        if choice:
            label, name, la, lo = choice[1]
            cfg.city.value = name
            cfg.latitude.value = "%.4f" % la
            cfg.longitude.value = "%.4f" % lo
            self["config"].invalidateCurrent()
            self["config"].l.invalidate()
            self["status"].setText(_("Location set: %s (%.4f, %.4f)") % (label, la, lo))

    def save(self):
        try:
            la, lo = float(cfg.latitude.value), float(cfg.longitude.value)
            assert -90 <= la <= 90 and -180 <= lo <= 180
        except Exception:
            self.session.open(MessageBox, _("Invalid coordinates"), MessageBox.TYPE_ERROR, timeout=5)
            return
        for x in self["config"].list:
            x[1].save()
        cfg.located.value = True
        cfg.located.save()
        cfg.bortle_detected.value = 0
        cfg.bortle_detected.save()
        configfile.save()
        self.close(True)

    def cancel(self):
        for x in self["config"].list:
            x[1].cancel()
        self.close(False)


# ================================================================ entry points
def main(session, **kwargs):
    session.open(AstroMain)


_WEB = []


def register_web():
    if _WEB:
        return
    try:
        from . import webif
        if webif.register():
            _WEB.append(True)
    except Exception:
        log("webif register", tb=True)


def Plugins(**kwargs):
    register_web()
    desc = _("Tonight's sky, planets, events, space weather and news")
    lst = [PluginDescriptor(name="AstroSky", description=desc, icon="plugin.png",
                            where=PluginDescriptor.WHERE_PLUGINMENU, fnc=main)]
    if cfg.ext_menu.value:
        lst.append(PluginDescriptor(name="AstroSky", description=desc,
                                    where=PluginDescriptor.WHERE_EXTENSIONSMENU, fnc=main))
    lst.append(PluginDescriptor(where=PluginDescriptor.WHERE_SESSIONSTART, fnc=sessionstart))
    return lst
