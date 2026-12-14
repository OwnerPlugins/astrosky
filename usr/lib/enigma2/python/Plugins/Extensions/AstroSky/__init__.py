#!/usr/bin/python
# -*- coding: utf-8 -*-
"""
AstroSky - astronomy for Enigma2
Hybrid skin: skins/fhd/<Class>.xml is the master, scaled to HD/FHD/WQHD.
A file in skins/hd/ or skins/wqhd/ with the same name overrides the master.
"""
import gettext
import os
import re

from Components.Language import language
from Tools.Directories import resolveFilename, SCOPE_PLUGINS
from enigma import getDesktop

__author__ = "Lululla"
__license__ = "GPL-v2"
__version__ = "1.1"

PluginLanguageDomain = 'AstroSky'
PluginLanguagePath = 'Extensions/AstroSky/locale'
PLUGIN_PATH = os.path.dirname(os.path.abspath(__file__))


def localeInit():
    gettext.bindtextdomain(PluginLanguageDomain,
                           resolveFilename(SCOPE_PLUGINS, PluginLanguagePath))


def _(txt):
    t = gettext.dgettext(PluginLanguageDomain, txt)
    return t if t and t != txt else gettext.gettext(txt)


localeInit()
language.addCallback(localeInit)

# ---------------------------------------------------------------- debug log
LOG_DIR = "/home/root/logs" if os.path.isdir("/home/root/logs") else "/tmp/AstroSky"
LOG_FILE = os.path.join(LOG_DIR, "AstroSky.log")


def log(msg, tb=False):
    """Append a line (and optionally the current traceback) to the debug log."""
    try:
        import time
        import traceback
        if not os.path.isdir(LOG_DIR):
            os.makedirs(LOG_DIR)
        if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 512 * 1024:
            os.rename(LOG_FILE, LOG_FILE + ".old")
        with open(LOG_FILE, "a") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
            if tb:
                f.write(traceback.format_exc() + "\n")
    except Exception:
        pass
    print("[AstroSky]", msg)


# ---------------------------------------------------------------- hybrid skin
try:
    SCREEN_W = getDesktop(0).size().width()
except Exception:
    SCREEN_W = 1920

if SCREEN_W >= 2560:
    RES = "wqhd"
elif SCREEN_W >= 1920:
    RES = "fhd"
else:
    RES = "hd"
SCALE = SCREEN_W / 1920.0


def sc(v):
    """Scale an FHD value to the current resolution."""
    return int(round(v * SCALE))


_PAIR = re.compile(r'\b(position|size|scrollbarSliderBorderWidth)="(-?\d+),\s*(-?\d+)"')
_NUM = re.compile(r'\b(itemHeight|scrollbarWidth|borderWidth|scrollbarSliderBorderWidth|'
                  r'cornerRadius|shadowOffset)="(\d+)"')
_FONT = re.compile(r'\b(font|valueFont|itemFont)="([^";]+);(\d+)"')


def scale_skin(xml):
    if SCALE == 1.0:
        return xml
    xml = _PAIR.sub(lambda m: '%s="%d,%d"' % (m.group(1), sc(int(m.group(2))), sc(int(m.group(3)))), xml)
    xml = _NUM.sub(lambda m: '%s="%d"' % (m.group(1), sc(int(m.group(2)))), xml)
    xml = _FONT.sub(lambda m: '%s="%s;%d"' % (m.group(1), m.group(2), sc(int(m.group(3)))), xml)
    return xml


def load_skin(name):
    for res in (RES, "fhd"):
        path = os.path.join(PLUGIN_PATH, "skins", res, name + ".xml")
        if os.path.exists(path):
            with open(path) as f:
                xml = f.read()
            return xml if res == RES and res != "fhd" else scale_skin(xml)
    return "<screen name=\"%s\" position=\"center,center\" size=\"%d,%d\"/>" % (name, sc(1200), sc(700))
