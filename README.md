<h1 align="center">🔭 AstroSky – Astronomy for Enigma2

![Version](https://img.shields.io/badge/version-1.2-blue)
[![Enigma2](https://img.shields.io/badge/Enigma2-Plugin-ff6600.svg)](https://www.enigma2.net)
![Python](https://img.shields.io/badge/Python3-only-orange.svg)
![Skin](https://img.shields.io/badge/skin-HD%20%7C%20FHD%20%7C%20WQHD-9cf)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Python package](https://github.com/OwnerPlugins/astrosky/actions/workflows/pylint.yml/badge.svg)](https://github.com/OwnerPlugins/astrosky/actions/workflows/pylint.yml)
</h1>

<p align="center">
  <a href="https://github.com/Belfagor2005">
    <img src="https://komarev.com/ghpvc/?username=Belfagor2005&label=Repository%20Views&color=blueviolet" alt="Visitors">
  </a>
</p>

<p align="center">
  <a href="https://ko-fi.com/lululla">
    <img src="https://img.shields.io/badge/_-Donate-red.svg?logo=githubsponsors&labelColor=555555&style=for-the-badge" alt="Donate via Ko-fi">
  </a>
  <a href="https://paypal.me/belfagor2005">
    <img src="https://img.shields.io/badge/_-Donate-green.svg?logo=githubsponsors&labelColor=555555&style=for-the-badge" alt="Donate via PayPal">
  </a>
</p>

<p align="center">
  <img src="usr/lib/enigma2/python/Plugins/Extensions/AstroSky/plugin.png" height="120">
</p>

---

**AstroSky** turns your Enigma2 receiver into an observatory guide: tonight's sky above **your** position,
planets, the Moon, sky events, satellites, eclipses, comets, deep-sky objects, space weather, live Sun
images and astronomy news – all on the TV, with a remote control.

All the astronomy is calculated **on the receiver** in pure Python (no numpy, no extra packages):
Sun, Moon and planets, rise/set times, conjunctions, eclipses, satellite passes (SGP4) and the sky maps.
Internet is used only for live data (weather, space weather, news, pictures, orbital elements).

- Python 3 images: **OpenPLi**, **OpenATV** and derivatives
- Hybrid skin: one master layout scaled to **HD, FHD and WQHD**
- Languages: English source + translations (Italian, German, Spanish, French and more)

---

## 📸 Screenshots

| Tonight's sky | Menu |
|:---:|:---:|
| <img src="screen/main.jpeg" width="420"> | <img src="screen/menu.jpeg" width="420"> |
| **Solar system – navigable map** | **Solar system – details** |
| <img src="screen/solar_system.jpeg" width="420"> | <img src="screen/solar_system2.jpeg" width="420"> |
| **Astronomical calendar** | **Day page** |
| <img src="screen/astronomical_calendar.jpeg" width="420"> | <img src="screen/details_calendar.jpeg" width="420"> |
| **Sky events** | **Deep sky tonight (Messier)** |
| <img src="screen/list_celestial_events.jpeg" width="420"> | <img src="screen/cielo_profondo.jpeg" width="420"> |
| **Satellites – ISS passes** | **Space weather** |
| <img src="screen/sat_iss.jpeg" width="420"> | <img src="screen/space_weather.jpeg" width="420"> |
| **Live images** | **News** |
| <img src="screen/live%20image.jpeg" width="420"> | <img src="screen/news.jpeg" width="420"> |

**Web interface** (OpenWebif → `http://<receiver-ip>/astrosky`)

<p align="center"><img src="screen/webif.jpg" width="860"></p>

---

## ✨ Features

### Tonight's sky (main screen)
- Live **sky dome** with planets, Moon, Sun, the stars down to magnitude 5 and **all 88 constellations** with their names
- **Horizon view** – what is above the horizon and what is hidden by the Earth
- **Earth globe** centred on your position with live day and night
- Moon card with the real NASA photo of the phase, live Sun picture (SDO) and Kp index
- Dark-sky hours and a **night rating** (clouds, humidity, seeing, Moon, light pollution)
- Table of the Moon and planets: rise, set, magnitude, best time and **where to look** (direction, height, "fists" above the horizon)
- Rotating line with tonight's events, the **object of the night** and the next visible **ISS pass**

### Observing
- **Plan of the evening** – what to look at and when, chosen for your instrument and your sky
- **Observing forecast** – the next 3 nights hour by hour: clouds, seeing, transparency, Moon, a score and the best hours
- **Planets at the telescope** – Jupiter's moons and their transits, the Great Red Spot, Saturn's rings, Mars' central meridian
- **Deep sky tonight** – the 110 Messier objects (OpenNGC data) with best time, direction and the instrument you need
- **Bright comets** from the Minor Planet Center orbital elements
- **Novae and supernovae** – the bright ones of the last weeks, with an alert when a new one appears
- **My instrument** – telescope/eyepieces/binoculars calculator (magnification, true field, exit pupil, limiting magnitude)
- **Sky quality (Bortle)** read automatically from the world light-pollution atlas
- **Moon map** – seas, craters and Apollo sites, with tonight's best targets near the terminator

### Events
- **Astronomical calendar** with a page for every day (sky map of the evening, Moon, NASA photos)
- Moon phases, conjunctions with planets, bright stars and Messier objects, oppositions, greatest elongations,
  quadratures, apogee/perigee, equinoxes and solstices, **lunar occultations**
- **Meteor showers** (major and minor) with the Moon interference
- **Eclipses** of the next 5 years with local circumstances (start, maximum, end, magnitude)

### Satellites
- Visible passes of the **ISS**, **Tiangong** and **Hubble** (SGP4) with direction, height and magnitude
- **Starlink trains** after each launch and **any satellite** by name or NORAD number
- Pass track drawn in the sky dome

### Solar system
- Navigable map with the Sun in the centre: **zoom 1–8** (from the Oort cloud to a close-up), panning, animation
- **Live mode**: the list follows the real clock every second – altitude and azimuth in your sky, distance in km, light time
- Asteroids, dwarf planets (JPL data) and the Voyager / New Horizons probes
- Detailed list with planet icons and a **green/red eye** for tonight's visibility
- Earth–Moon system and the whole Earth

### Space and news
- **Space weather**: Kp index and forecast, solar wind, solar flares, near-Earth asteroids (NOAA, NASA)
- **Live images**: the Sun from SDO in several wavelengths, SOHO coronagraphs, aurora forecast
- **News** from 20 sources (NASA, ESA, INAF, ASI and more) with **automatic translation**
- **Rocket launches** with live countdown and **Today in space history**
- **Space gallery**: Hubble, Webb, ESO, NASA and the raw images of the Mars rovers

### Everywhere
- **Pop-up alerts while watching TV**: visible ISS passes, geomagnetic storms, **aurora visible from your place**, tonight's events
- **Reminders**: BLUE on an event, a pass, an eclipse or a launch and AstroSky reminds you before it
- **HELP** key on every screen, complete guide in the menu
- **Web page** in OpenWebif
- Automatic position from the internet, city search or exact coordinates
- **Automatic updates** from GitHub: daily check, install the new version from the About screen (INFO → YELLOW)

---

## 📥 Installation

### Online installer (recommended)
```bash
wget -q --no-check-certificate https://raw.githubusercontent.com/OwnerPlugins/astrosky/main/installer.sh -O - | /bin/sh
```

### IPK
Download the latest `.ipk` from the **Releases** page and install it:
```bash
opkg install --force-reinstall /tmp/enigma2-plugin-extensions-astrosky_*_all.ipk
```

Restart the GUI after the installation.

### Updates
From version 1.1 AstroSky updates itself: open **INFO (About)** – if a new version is on GitHub,
**YELLOW** installs it and restarts the GUI. A daily check shows a pop-up when a new version is out
(Setup → *Check for updates automatically*). The receiver needs `ca-certificates` for the secure download.

### What's new in 1.2
See **[CHANGES.txt](CHANGES.txt)**.

---

## 🎮 Remote control

| Key | Main screen |
|---|---|
| ▲ ▼ | choose an object in the table |
| ◄ ► | sky dome / horizon view / Earth globe |
| OK | details of the selected object |
| MENU | all the screens and the setup |
| INFO | about, credits and support |
| HELP | the guide of the current screen |
| 🟢 🟡 🔵 | space weather · news · live images |

Every screen has its own **HELP** page. The complete guide is also online: **[GUIDE.md](GUIDE.md)**.

---

## ⚙️ Setup

- **Position**: detected from the internet at the first start; search your city or enter the exact coordinates
  (Google Maps → right click → copy coordinates)
- **Sky quality (Bortle)**: automatic or manual
- **My instrument**: telescope, eyepieces and binoculars
- **Alerts**: ISS passes, geomagnetic storms, evening summary
- **Solar system live refresh**: every second (default) up to every 5 minutes, or off
- **Automatic update check** (daily)
- Constellation lines, news feed, automatic translation

Debug log: `/home/root/logs/AstroSky.log` (or `/tmp/AstroSky/` if the folder does not exist).

---

## 🙏 Credits

- Development: **Lululla** ([Belfagor2005](https://github.com/Belfagor2005) · [OwnerPlugins](https://github.com/OwnerPlugins))
- Ephemeris algorithms: Paul Schlyter, Jean Meeus
- SGP4 satellite propagator: [python-sgp4](https://github.com/brandon-rhodes/python-sgp4) by Brandon Rhodes (MIT)
- Messier catalogue: [OpenNGC](https://github.com/mattiaverga/OpenNGC) by Mattia Verga (CC-BY-SA 4.0)
- Stars and constellations: [d3-celestial](https://github.com/ofrohn/d3-celestial) by Olaf Frohn (BSD), HYG database by David Nash (CC BY-SA)
- Data: NOAA SWPC, NASA (SDO, NeoWs, Image Library, Mars rovers), ESA/NASA SOHO, JPL Small-Body Database,
  Minor Planet Center, CelesTrak, Open-Meteo, 7Timer!, The Space Devs, Wikipedia, lightpollutionmap.info,
  Latest Supernovae (D. Bishop), Koji Mukai's list of recent galactic novae (NASA GSFC), NOAA OVATION aurora model
- Pictures: NASA Scientific Visualization Studio (Moon), ESA/Hubble, ESA/Webb, ESO
- News: NASA, ESA, INAF, ASI, Coelum, Astronomia.com, Phys.org, Universe Today, Space.com, EarthSky and others

---

## ☕ Support

If you like AstroSky, you can buy me a coffee:
[Ko-fi](https://ko-fi.com/lululla) · [PayPal](https://paypal.me/belfagor2005) – the QR codes are also in the plugin (INFO key).

---

## 📄 License

GPL-3.0 – see [LICENSE](LICENSE). Third-party data and code keep their own licences
(see `CREDITS.txt` in the plugin folder).
