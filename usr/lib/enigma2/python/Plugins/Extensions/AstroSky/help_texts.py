# -*- coding: utf-8 -*-
"""AstroSky - help pages (HELP key on every screen) and the complete guide (MENU)."""
from . import _

# order of the pages in the complete guide
ORDER = ("Intro", "AstroMain", "Menu", "AstroPlanner", "AstroCalendar", "AstroDay", "AstroEvents", "AstroDetail",
         "AstroForecast", "AstroSolar", "AstroSat", "AstroDeepSky", "AstroDSO", "AstroComets", "AstroTransients", "AstroMoonMap", "AstroEclipses",
         "AstroEclipse", "AstroSpaceWeather", "AstroPhotos", "AstroNews", "AstroNewsDetail", "AstroLaunches",
         "AstroHistory", "AstroGallery", "AstroTelescope", "AstroSetup", "Alerts", "WebIf", "AstroAbout",
         "AstroLog", "Glossary", "Troubleshooting")


def pages():
    return {
        "Intro": (_("Welcome to AstroSky"), [
            _("AstroSky shows what happens in the sky above YOUR position: planets, the Moon, stars, events, satellites, eclipses, comets and deep-sky objects, plus space weather, live pictures and astronomy news."),
            _("All the astronomy is calculated on the receiver, so the sky, the planets and the events work even without internet. Internet is used for weather, space weather, news, pictures and orbital data."),
            "",
            _("GETTING STARTED"),
            _("1. At the first start AstroSky detects your position from the internet (city level)."),
            _("2. For precise times and directions open MENU > Setup and search your city or enter your exact coordinates."),
            _("3. Open MENU > My instrument and sky quality and tell AstroSky what you observe with."),
            _("4. In every screen press HELP to read what it shows and which keys you can use."),
            "",
            _("HOW TO READ DIRECTIONS AND HEIGHTS"),
            _("Directions: N north, E east, S south, W west (and NE, SE, SW, NW). Azimuth in degrees: 0 north, 90 east, 180 south, 270 west."),
            _("Height (altitude) above the horizon in degrees: 0 on the horizon, 90 straight overhead (the zenith). A fist at arm's length covers about 10 degrees."),
            _("Magnitude: the brightness. Smaller numbers are brighter; negative numbers are very bright (Venus -4, Jupiter -2). Under a dark sky the eye reaches about magnitude 6."),
            _("All times are local times of your receiver."),
        ]),
        "AstroMain": (_("Tonight's sky (main screen)"), [
            _("WHAT YOU SEE"),
            _("Left: the sky above you, live. Three views, change them with LEFT/RIGHT:"),
            _("  Sky dome: the whole sky as seen lying on your back, north at the top, east on the left. Planets, Moon, bright stars and constellation lines move every minute."),
            _("  The dome shows the stars down to magnitude 5 (about what you see from a dark place) and all 88 constellations with their names (Setup: Faint stars in the sky dome)."),
            _("  The pink circle marks the object of the night; the orange dashed line is the track of the next visible ISS pass."),
            _("  Horizon view: what is above the horizon (visible) and what is below it (hidden by the Earth). East on the left, west on the right."),
            _("  Earth globe: the Earth centred on your position with live day and night."),
            _("Top right: Moon card (phase photo, rise/set, distance) and live Sun picture with the Kp index."),
            _("Middle: dark-sky hours, sky quality (Bortle) and the night rating (clouds, humidity, seeing, Moon, light pollution)."),
            _("Yellow line: tonight's events, the object of the night, visible satellite passes and the events of the coming days, one at a time."),
            _("Table: rise, set, magnitude, best time and direction for the Moon and every planet. Green = visible tonight."),
            _("The box at the bottom left tells you where to look for the object selected in the table."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose an object in the table (the box at the bottom left tells you where to look)"),
            _("OK: details of the selected object"),
            _("LEFT/RIGHT: change the left view"),
            _("MENU: calendar, solar system, satellites, deep sky, eclipses and all the other screens, setup"),
            _("INFO: about, credits and support (QR codes)"),
            _("HELP: the guide of the current screen"),
            _("GREEN: space weather  -  YELLOW: news  -  BLUE: live images  -  RED/EXIT: close"),
        ]),
        "Menu": (_("The menu (MENU key)"), [
            _("Plan of the evening: what to look at tonight and when."),
            _("Observing forecast: clouds, seeing, Moon and aurora for the next 3 nights."),
            _("Astronomical calendar: the month, day by day."),
            _("Solar system: navigable map with the Sun in the centre."),
            _("Deep sky tonight: the Messier objects you can see tonight."),
            _("Satellites: visible passes of the ISS and other satellites."),
            _("Bright comets: comets you can look for now."),
            _("Novae and supernovae: stars that exploded or flared up in the last weeks."),
            _("Eclipses: solar and lunar eclipses of the next years."),
            _("Moon map: seas, craters and the best targets of tonight."),
            _("Rocket launches and Today in space history."),
            _("Space gallery: Hubble, Webb, ESO, NASA and the Mars rovers."),
            _("Sky events list, Space weather, News, Live images."),
            _("My instrument and sky quality, Setup / position."),
            _("Complete guide (this text), About AstroSky, Show debug log."),
        ]),
        "AstroForecast": (_("Observing forecast"), [
            _("The next 3 nights hour by hour, from the end of the twilight to the dawn: clouds (low, mid and high), seeing and transparency (7Timer), humidity, temperature and the Moon."),
            _("Every hour and every night gets a score from 0 to 10: clouds count most, then the Moon, the seeing and the transparency. Green hours are good for observing."),
            _("Seeing is the steadiness of the air (important for planets and the Moon), transparency is how clear it is (important for galaxies and nebulae). On both scales 1 is the best and 8 the worst."),
            _("Under tonight you also find the chance of an aurora from your place (NOAA OVATION model, updated every 30 minutes)."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose a night or an hour  -  GREEN or OK: jump to the best night"),
        ]),
        "AstroPlanner": (_("Plan of the evening"), [
            _("A ready-made programme for tonight: what to look at and when, in order of time, chosen for your instrument and the quality of your sky."),
            _("Planets, the Moon and the best Messier objects are placed when they are high; satellite passes and sky events keep their exact time."),
            _("Objects too faint for your instrument or for your sky are left out."),
            "",
            _("KEYS"),
            _("GREEN: instrument (naked eye, binoculars, telescope)"),
            _("YELLOW: plan from sunset / from now"),
            _("OK on a deep-sky object: details and photos"),
        ]),
        "AstroCalendar": (_("Astronomical calendar"), [
            _("The month at a glance: every day shows how much of the Moon is lit and up to two events. The green frame is the selected day, today's number is yellow."),
            _("On the right: Sun and Moon times, the events of the selected day with their best visibility, active meteor showers."),
            "",
            _("KEYS"),
            _("Arrows: move the selection (LEFT/RIGHT one day, UP/DOWN one week)"),
            _("OK: open the day page with sky map and photos"),
            _("YELLOW / BLUE: previous / next month"),
            _("GREEN: list of all events"),
            _("CH+ / CH-: scroll the day details"),
        ]),
        "AstroDay": (_("Day page"), [
            _("Everything about one day: the sky that evening, the Moon photo for that phase, all events with explanations and NASA photos related to the main event."),
            "",
            _("KEYS"),
            _("GREEN: sky map at 21:00, midnight or 05:00"),
            _("YELLOW / BLUE: previous / next photo"),
            _("LEFT/RIGHT: previous / next day"),
            _("UP/DOWN or CH+/CH-: scroll the text"),
        ]),
        "AstroEvents": (_("Events list"), [
            _("All coming events in order: Moon phases, conjunctions, oppositions, meteor showers, eclipses, apogee/perigee, quadratures, equinoxes and solstices."),
            _("Conjunction: two objects close together in the sky. Opposition: a planet opposite the Sun, at its best. Occultation: the Moon passes in front of a star or a planet."),
            _("The box at the bottom explains the selected event."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose an event  -  OK: open that day"),
            _("GREEN: filter by type (all, Moon, planets, meteors, eclipses and seasons)"),
            _("BLUE: remind me before this event"),
        ]),
        "AstroDetail": (_("Object details"), [
            _("Where to look now and at the best time of the night, rise/transit/set, magnitude, distance, phase, constellation and a short description."),
            _("Tip: a fist at arm's length covers about 10 degrees of sky."),
            _("For the planets: the apparent size. For Jupiter: where its four big moons are now (drawn under the text), the Great Red Spot and the moon events of tonight. For Saturn: how open the rings are. For Mars: which face is turned to us."),
            "",
            _("KEYS"),
            _("UP/DOWN: scroll  -  OK/EXIT: back"),
        ]),
        "AstroSolar": (_("Solar system"), [
            _("Map on the left with the Sun in the centre, list on the right with icon, details and an eye: green = visible tonight, red = not visible."),
            _("Green lines go from the Earth to the planets you can see; red dashed lines to those too close to the Sun. The blue sector is the night side of the Earth."),
            _("The list also contains the Moon, the main asteroids, the dwarf planets (JPL data) and the Voyager and New Horizons probes."),
            "",
            _("ZOOM (number keys 1-8 or CH+/CH-)"),
            _("5 = the whole planetary system (start). 4, 3, 2, 1 = wider: Pluto, Kuiper belt, heliopause and Voyager probes, Oort cloud and Sedna."),
            _("6, 7, 8 = closer: up to Jupiter, inner planets, close-up. From zoom 6 the map follows the object chosen in the list."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose an object (the map centres on it from zoom 6)"),
            _("LEFT/RIGHT: one day back / forward"),
            _("GREEN: back to now and to live mode. In live mode the numbers of the list follow the real clock (Setup: Solar system: live refresh, default every second): altitude and azimuth in your sky, distance in km and light time. The map is redrawn once a minute."),
            _("OK: navigation mode - the arrows move the map; OK again to go back to the list"),
            _("INFO: Earth-Moon system, then the whole Earth"),
            _("YELLOW: play/pause the animation  -  BLUE: animation speed"),
        ]),
        "AstroSat": (_("Satellites"), [
            _("Passes of the ISS, the Chinese station Tiangong and the Hubble telescope over your position in the next 3 days."),
            _("A pass is visible when the satellite is lit by the Sun while your sky is dark: usually in the first hours after sunset or before dawn."),
            _("The text below tells you where it appears, how high it climbs, where it disappears and how bright it is."),
            _("A satellite looks like a bright star moving steadily, without blinking lights. It may fade suddenly when it enters the Earth's shadow."),
            "",
            _("KEYS"),
            _("GREEN: only visible passes / all passes"),
            _("YELLOW: where the ISS is right now"),
            _("BLUE: remind me before this pass"),
            _("MENU: add any satellite by name or NORAD number, remove it, show or hide the Starlink trains"),
            _("Starlink trains: in the first days after a launch the new Starlink satellites fly in a line, like a string of pearls. AstroSky finds them by itself."),
            _("Alerts before each visible pass can be enabled in the setup."),
        ]),
        "AstroTransients": (_("Novae and supernovae"), [
            _("Supernovae brighter than magnitude 16 in other galaxies (Latest Supernovae, D. Bishop) and the novae of our Galaxy of the last 4 months (K. Mukai, NASA)."),
            _("A supernova is a star that explodes: for a few weeks it can be as bright as its whole galaxy. A nova is a white dwarf that suddenly brightens by thousands of times."),
            _("A star marks the ones discovered in the last 7 days. For each object: magnitude, best time and direction tonight and the instrument you need."),
            _("With the evening alert AstroSky also tells you when a bright new one appears (Setup)."),
            "",
            _("KEYS"),
            _("GREEN: only the visible ones / all"),
        ]),
        "AstroDeepSky": (_("Deep sky tonight (Messier)"), [
            _("The 110 objects of the Messier catalogue that rise above 20 degrees in tonight's dark hours: galaxies, star clusters and nebulae, best ones first."),
            _("For each object: best time, direction, height, magnitude and the instrument you need (naked eye, binoculars, small telescope)."),
            _("Objects shown in grey with 'sky too bright' are too faint for your instrument under your sky (see My instrument and sky quality)."),
            _("Every day one of the best is chosen as the 'object of the night' and shown on the main screen."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose  -  OK: details and NASA photos"),
            _("GREEN: filter (all, naked eye and binoculars, galaxies, clusters, nebulae)"),
        ]),
        "AstroDSO": (_("Deep-sky object"), [
            _("Type, constellation, magnitude, size, where to look tonight and the instrument you need, with photos from the NASA library."),
            "",
            _("KEYS"),
            _("YELLOW: next photo  -  UP/DOWN: scroll  -  OK/EXIT: back"),
        ]),
        "AstroComets": (_("Bright comets"), [
            _("Comets brighter than magnitude 12, computed from the orbital elements of the Minor Planet Center (updated every day)."),
            _("For each comet: magnitude, distance, best time and direction tonight, days to perihelion and the instrument you need."),
            _("Comet brightness is hard to predict: a comet can be brighter or fainter than expected."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose  -  OK: NASA photos"),
        ]),
        "AstroMoonMap": (_("Moon map"), [
            _("The Moon with the main seas, craters and the Apollo landing sites, and the shadow of tonight's phase."),
            _("Yellow names are near the terminator, where long shadows make craters and mountains stand out: the best targets tonight. Green = lit, grey = in the dark."),
            "",
            _("KEYS"),
            _("LEFT/RIGHT or YELLOW/BLUE: one day back / forward  -  GREEN: today"),
        ]),
        "AstroEclipses": (_("Eclipses"), [
            _("Solar and lunar eclipses of the next 5 years, with their type and whether you can see them from your position."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose  -  OK: local times, magnitude and globe"),
            _("BLUE: remind me before this eclipse"),
        ]),
        "AstroEclipse": (_("Eclipse details"), [
            _("For a solar eclipse: start, maximum and end times for your position, how much of the Sun is covered and where to look. For a lunar eclipse: how high the Moon is."),
            _("The globe shows the Earth at the moment of the eclipse: solar eclipses are seen from the day side, lunar eclipses from the night side."),
            _("Never look at the Sun without certified eclipse glasses."),
            "",
            _("KEYS"),
            _("UP/DOWN: scroll  -  OK/EXIT: back"),
        ]),
        "AstroSpaceWeather": (_("Space weather"), [
            _("Geomagnetic activity (Kp index), solar wind, solar flux, solar flares of the last 7 days and asteroids passing near the Earth. Data from NOAA and NASA."),
            _("Kp 5 or more means a geomagnetic storm: with Kp 7+ the aurora can be seen even from Italy."),
            _("Solar flares: classes C, M and X, each ten times stronger than the previous one."),
            "",
            _("KEYS"),
            _("GREEN: next image (aurora oval, Sun, CMEs)  -  UP/DOWN: scroll"),
        ]),
        "AstroPhotos": (_("Live images"), [
            _("Pictures updated by the observatories every few minutes: the Sun in different wavelengths (SDO), coronal mass ejections (SOHO) and the aurora forecast."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose  -  GREEN: reload"),
        ]),
        "AstroNews": (_("News"), [
            _("Astronomy news from many sources (NASA, ESA, INAF, ASI and others). 'All sources' shows the latest ones from every feed, newest first."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose  -  OK: read the article"),
            _("GREEN / YELLOW: previous / next source"),
            _("BLUE: upcoming rocket launches"),
        ]),
        "AstroNewsDetail": (_("Article"), [
            _("Full text and picture of the article. If the feed only has a summary, AstroSky downloads the whole page."),
            "",
            _("KEYS"),
            _("BLUE: translate into your language / back to the original"),
            _("UP/DOWN: scroll  -  OK/EXIT: back"),
        ]),
        "AstroLaunches": (_("Rocket launches"), [
            _("The next rocket launches in the world with a live countdown, rocket, launch pad, orbit and mission."),
            "",
            _("KEYS"),
            _("OK: details and picture  -  YELLOW: today in space history"),
            _("BLUE: remind me before the launch"),
        ]),
        "AstroHistory": (_("Today in space history"), [
            _("Space and astronomy events that happened on this day in past years (from Wikipedia)."),
        ]),
        "AstroGallery": (_("Space gallery"), [
            _("The latest pictures from Hubble, Webb, ESO and NASA and the raw images of the Mars rovers Perseverance and Curiosity."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose a picture  -  OK: description"),
            _("GREEN / YELLOW: previous / next source"),
        ]),
        "AstroTelescope": (_("My instrument"), [
            _("Enter your telescope (aperture, focal length, eyepieces) and binoculars: AstroSky calculates magnification, true field, exit pupil, faintest star and resolving power."),
            _("Sky quality: Bortle 1 is a perfectly dark sky, 9 is a city centre. 'Automatic' reads it from the world light-pollution atlas for your position."),
            _("The instrument and the sky quality decide which objects the plan of the evening and the deep-sky list suggest."),
            "",
            _("KEYS"),
            _("LEFT/RIGHT or numbers: change a value  -  GREEN: save  -  RED: cancel"),
        ]),
        "AstroSetup": (_("Setup"), [
            _("Your position is used for every calculation. For the best precision enter the coordinates of your observing place (for example from Google Maps: right click > copy coordinates)."),
            "",
            _("OPTIONS"),
            _("City name, latitude, longitude: your observing place (decimal degrees, north and east positive)."),
            _("Minimum altitude for 'visible': below this height an object counts as not visible (trees, houses)."),
            _("Events: days ahead: how far the events list looks into the future."),
            _("Default news feed: the source opened first in the news."),
            _("Use 7Timer seeing forecast: adds seeing and transparency to the night rating."),
            _("Show constellation lines: the figures and names of the 88 constellations in the sky dome."),
            _("Faint stars in the sky dome: down to which magnitude the stars are drawn (5.0 is a dark country sky, 4.0 a suburb)."),
            _("Reminders: how many minutes before an event, a pass, an eclipse or a launch you are reminded."),
            _("Solar system: live refresh: how often the numbers of the solar system list follow the real clock (off, every second up to every 5 minutes)."),
            _("Sky quality (Bortle): automatic from the atlas or chosen by you."),
            _("Translate news automatically: articles are translated into the language of the receiver."),
            _("Pop-up alerts: see the Alerts page of this guide."),
            _("Check for updates automatically: once a day AstroSky looks for a new version on GitHub and tells you with a pop-up."),
            _("Show in extensions menu: AstroSky also in the blue-button menu (needs a GUI restart)."),
            "",
            _("KEYS"),
            _("YELLOW: search a city  -  BLUE: detect the position from internet"),
            _("GREEN: save  -  RED: cancel"),
        ]),
        "Alerts": (_("Alerts while watching TV"), [
            _("AstroSky can show a small pop-up while you watch TV. Enable or disable each type in Setup."),
            _("Satellite passes: a few minutes before a visible pass of the ISS or of another satellite, with where to look."),
            _("Geomagnetic storms: when the Kp index reaches 5 or more (possible aurora)."),
            _("Evening summary: at the chosen hour, tonight's events (meteor showers, conjunctions, eclipses, oppositions)."),
            _("Aurora: when the NOAA model gives a chance of aurora visible from your place, during the night."),
            _("Novae and supernovae: when a bright new one is discovered."),
            _("Reminders: press BLUE on an event, a satellite pass, an eclipse or a launch; AstroSky reminds you before it (Setup: Reminders), even with the other alerts switched off."),
            _("The alerts start a few minutes after the receiver is switched on."),
        ]),
        "WebIf": (_("Web page"), [
            _("If OpenWebif is installed, AstroSky is also available in the browser of your phone or computer: http://IP-of-the-receiver/astrosky"),
            _("It shows tonight's planets, the object of the night and the best deep-sky objects, satellite passes, the events of the month and the eclipses."),
            _("The page is registered when Enigma2 starts: after installing AstroSky restart the GUI once."),
        ]),
        "AstroAbout": (_("About AstroSky"), [
            _("Version, author, credits for the data and the calculations, and the QR codes to support the development."),
            "",
            _("UPDATES"),
            _("When the screen opens AstroSky checks GitHub for a newer version. If there is one, it shows what is new and YELLOW installs it: only the plugin folder is replaced, then the GUI restarts."),
            _("AstroSky also checks once a day by itself and shows a pop-up when a new version is out (Setup: Check for updates automatically)."),
            _("The receiver needs the CA certificates for the secure download: opkg install ca-certificates"),
            "",
            _("KEYS"),
            _("GREEN: check now  -  YELLOW: install the new version  -  UP/DOWN: scroll the credits  -  OK/EXIT: back"),
        ]),
        "AstroLog": (_("Debug log"), [
            _("Errors and failed downloads, newest first. Send this file to the developer when something does not work."),
            _("File: /home/root/logs/AstroSky.log (or /tmp/AstroSky/ when that folder does not exist). Lines starting with 'slow:' show operations that took more than 1.5 seconds."),
            "",
            _("KEYS"),
            _("UP/DOWN: scroll  -  OK/EXIT: back"),
        ]),
        "Glossary": (_("Glossary"), [
            _("Zenith: the point straight above you. Nadir: the point below your feet."),
            _("Azimuth: the direction along the horizon, from north (0) through east (90), south (180) and west (270)."),
            _("Transit (culmination): the moment when an object is highest in the sky, due south from the northern hemisphere."),
            _("Twilight: civil (Sun down to -6), nautical (-12), astronomical (-18). Real darkness starts after astronomical twilight."),
            _("Elongation: the angle between a planet and the Sun. Mercury and Venus are best at greatest elongation."),
            _("Opposition: an outer planet opposite the Sun, visible all night and at its brightest."),
            _("Conjunction: two objects close together in the sky (only a perspective effect)."),
            _("Perigee / apogee: the Moon at its closest / farthest from the Earth."),
            _("Terminator: the line between day and night on the Moon; craters look best near it."),
            _("AU (astronomical unit): the Earth-Sun distance, about 150 million km."),
            _("Seeing: the steadiness of the air. Transparency: how clear the air is."),
            _("Bortle scale: sky darkness from 1 (perfectly dark) to 9 (city centre)."),
            _("Kp index: geomagnetic activity from 0 to 9; 5 or more is a storm."),
            _("ZHR: the number of meteors per hour that a shower would show under perfect conditions."),
        ]),
        "Troubleshooting": (_("Problems and questions"), [
            _("Times or directions look wrong: check your position in Setup and the time zone of the receiver."),
            _("Weather, news or pictures do not appear: the internet connection or that website is not available; the rest of AstroSky keeps working. Look at the debug log."),
            _("No satellite passes: the orbital data could not be downloaded; AstroSky uses the last copy and tries again later."),
            _("The web page answers 'Not found': restart the GUI once after the installation, OpenWebif must be installed."),
            _("The receiver feels slow for a few seconds: heavy calculations run in the background when a screen opens and are cached afterwards."),
            _("Something else: send the debug log (MENU > Show debug log) to the developer."),
        ]),
    }


def text_for(name):
    p = pages().get(name)
    if not p:
        return _("AstroSky"), _("No help for this screen.")
    return p[0], "\n".join(p[1]) + "\n\n" + _("Press HELP in any screen to read its guide. MENU > Complete guide shows all of them.")


def full_text():
    pg = pages()
    out = []
    for k in ORDER:
        if k not in pg:
            continue
        title, lines = pg[k]
        out.append(u"★ " + title.upper())
        out.extend(lines)
        out.append("")
    return "\n".join(out)


def markdown():
    """The same guide as Markdown (GUIDE.md in the repository)."""
    pg = pages()
    out = ["# " + _("AstroSky - complete guide"), ""]
    for k in ORDER:
        if k not in pg:
            continue
        title, lines = pg[k]
        out.append("## " + title)
        out.append("")
        for ln in lines:
            if not ln:
                out.append("")
            elif ln.isupper() or ln.endswith("-8 or CH+/CH-)"):
                out.append("**" + ln + "**")
                out.append("")
            elif ln[0].isdigit():
                out.append(ln.strip())
            else:
                out.append(("- " + ln.strip()) if not ln.startswith("  ") else ("  - " + ln.strip()))
        out.append("")
    return "\n".join(out)
