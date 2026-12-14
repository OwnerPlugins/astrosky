# -*- coding: utf-8 -*-
"""AstroSky updates from the GitHub repository.

check(): reads __version__ from the plugin's __init__.py on the main branch (and the optional
CHANGES.txt in the repository root) and compares it with the installed version.
install(): downloads the archive of the release tag v<version> (fallback: main branch), checks
that every file belongs to the plugin folder and extracts only that folder.

Security (the archive is installed as root): HTTPS with the certificate CHECKED, GitHub hosts
only, size limit, no links, no paths outside the plugin folder. A receiver without CA
certificates cannot update: opkg install ca-certificates
"""
import os
import re
import ssl
import tarfile
import time

try:
    from urllib.request import Request, urlopen
except ImportError:  # pragma: no cover
    from urllib2 import Request, urlopen

from . import _, __version__, log

REPO = "Belfagor2005/astrosky"
BRANCH = "main"
REPO_URL = "https://github.com/%s" % REPO
PLUGIN_REL = "usr/lib/enigma2/python/Plugins/Extensions/AstroSky/"
INIT_URL = "https://raw.githubusercontent.com/%s/%s/%s__init__.py" % (REPO, BRANCH, PLUGIN_REL)
CHANGES_URL = "https://raw.githubusercontent.com/%s/%s/CHANGES.txt" % (REPO, BRANCH)
TAG_URL = "https://codeload.github.com/%s/tar.gz/refs/tags/v%%s" % REPO
MAIN_URL = "https://codeload.github.com/%s/tar.gz/refs/heads/%s" % (REPO, BRANCH)
TMP_FILE = "/tmp/astrosky_update.tar.gz"
MAX_SIZE = 40 * 1024 * 1024
ALLOWED_HOSTS = ("raw.githubusercontent.com", "github.com", "codeload.github.com",
                 "objects.githubusercontent.com")
STATE = {"info": None}


class UpdateError(Exception):
    pass


def version_tuple(v):
    out = []
    for part in str(v or "0").strip().lstrip("vV").split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        out.append(int(digits) if digits else 0)
    while len(out) < 3:
        out.append(0)
    return tuple(out)


def is_newer(remote, local=__version__):
    return version_tuple(remote) > version_tuple(local)


def _host(url):
    return url.split("://", 1)[-1].split("/", 1)[0].split("@")[-1].split(":")[0].lower()


def _get(url, timeout=20, max_bytes=MAX_SIZE):
    """HTTPS with a checked certificate, from GitHub only."""
    if not url.startswith("https://") or _host(url) not in ALLOWED_HOSTS:
        raise UpdateError(_("invalid address"))
    req = Request(url, headers={"User-Agent": "AstroSky/%s Enigma2" % __version__})
    try:
        resp = urlopen(req, timeout=timeout, context=ssl.create_default_context())
        if _host(resp.geturl()) not in ALLOWED_HOSTS:
            raise UpdateError(_("invalid address"))
        data = resp.read(max_bytes + 1)
    except UpdateError:
        raise
    except Exception as e:
        text = u"%s" % e
        if "CERTIFICATE" in text.upper() or "SSL" in text.upper():
            raise UpdateError(_("the GitHub certificate cannot be checked on this receiver "
                                "(install the package ca-certificates)"))
        raise
    if len(data) > max_bytes:
        raise UpdateError(_("download too large"))
    return data


def check():
    """In a thread. Returns a dict: version, newer, changes, checked."""
    raw = _get(INIT_URL + "?t=%d" % int(time.time() // 600), max_bytes=64 * 1024).decode("utf-8", "replace")
    m = re.search(r"""^__version__\s*=\s*["']([^"']+)["']""", raw, re.M)
    if not m:
        raise UpdateError(_("no version found on GitHub"))
    ver = m.group(1).strip()
    changes = []
    if is_newer(ver):
        try:
            txt = _get(CHANGES_URL, max_bytes=64 * 1024).decode("utf-8", "replace")
            changes = [l.strip().lstrip("-*• ").strip() for l in txt.splitlines() if l.strip()][:12]
        except Exception:
            pass
    info = {"version": ver, "newer": is_newer(ver), "changes": changes, "checked": time.time()}
    STATE["info"] = info
    log("update check: GitHub %s, installed %s" % (ver, __version__))
    return info


def _plugin_members(tar):
    """Members of the plugin folder with the archive's top folder stripped; anything odd is refused."""
    out = []
    for m in tar.getmembers():
        parts = m.name.lstrip("./").split("/", 1)
        if len(parts) < 2:
            continue
        rel = parts[1]
        if not rel.startswith(PLUGIN_REL):
            continue
        if ".." in rel.split("/") or m.issym() or m.islnk() or m.isdev():
            raise UpdateError(_("the archive contains a misplaced file: %s") % rel[:80])
        if not (m.isfile() or m.isdir()):
            continue
        m.name = rel
        m.mode = (m.mode | 0o644) & 0o755
        m.uid = m.gid = 0
        out.append(m)
    if not any(m.name.endswith("/plugin.py") for m in out):
        raise UpdateError(_("the archive does not contain AstroSky"))
    return out


def install(version, progress=None, root="/"):
    """In a thread: download, check and install. Raises UpdateError when something is wrong."""
    if progress:
        progress(_("Downloading version %s...") % version)
    try:
        data = _get(TAG_URL % version, timeout=90)
    except Exception as e:
        log("update: tag v%s not available (%r), using the main branch" % (version, e))
        data = _get(MAIN_URL, timeout=90)
    if not data:
        raise UpdateError(_("empty download"))
    with open(TMP_FILE, "wb") as f:
        f.write(data)
    if progress:
        progress(_("Installing..."))
    try:
        with tarfile.open(TMP_FILE, "r:gz") as tar:
            members = _plugin_members(tar)
            try:
                tar.extractall(root, members=members, filter="fully_trusted")  # checked above
            except TypeError:  # older Python
                tar.extractall(root, members=members)
    except tarfile.TarError as e:
        raise UpdateError(_("unreadable archive: %s") % e)
    finally:
        try:
            os.remove(TMP_FILE)
        except OSError:
            pass
    _clean_pyc(os.path.join(root, PLUGIN_REL))
    log("update: version %s installed" % version)
    return version


def _clean_pyc(folder):
    """Remove old compiled files: Python recompiles the new sources at restart."""
    for base, dirs, files in os.walk(folder):
        for name in files:
            if name.endswith((".pyc", ".pyo")):
                try:
                    os.remove(os.path.join(base, name))
                except OSError:
                    pass
