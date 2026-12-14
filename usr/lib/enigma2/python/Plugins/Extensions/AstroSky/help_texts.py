# -*- coding: utf-8 -*-
"""AstroSky - help pages shown with the HELP key (one per screen)."""
from . import _

ORDER = ("AstroMain", "AstroCalendar", "AstroDay", "AstroEvents", "AstroDetail", "AstroSolar", "AstroSat",
         "AstroPlanner", "AstroComets", "AstroTelescope", "AstroMoonMap", "AstroLaunches", "AstroHistory", "AstroGallery", "AstroDeepSky", "AstroDSO", "AstroEclipses", "AstroEclipse",
         "AstroSpaceWeather", "AstroNews", "AstroNewsDetail", "AstroPhotos", "AstroSetup", "AstroLog")


def pages():
    return {
        "AstroMain": (_("Tonight's sky (main screen)"), [
            _("WHAT YOU SEE"),
            _("Left: the sky above you, live. Three views, change them with LEFT/RIGHT:"),
            _("  Sky dome: the whole sky as seen lying on your back, north at the top, east on the left. Planets, Moon, bright stars and constellation lines move every minute."),
            _("  Horizon view: what is above the horizon (visible) and what is below it (hidden by the Earth). East on the left, west on the right."),
            _("  Earth globe: the Earth centred on your position with live day and night."),
            _("Top right: Moon card (phase photo, rise/set, distance) and live Sun picture with the Kp index."),
            _("Middle: dark-sky hours and the night rating (clouds, humidity, seeing)."),
            _("Yellow line: tonight's events and the events of the coming days, it changes every few seconds."),
            _("Table: rise, set, magnitude, best time and direction for the Moon and every planet. Green = visible tonight."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose an object in the table (the box at the bottom left tells you where to look)"),
            _("OK: details of the selected object"),
            _("LEFT/RIGHT: change the left view"),
            _("INFO: about, credits and support (QR codes)"),
            _("MENU: calendar, solar system, satellites, deep sky, eclipses and all the other screens, setup"),
            _("GREEN: space weather  -  YELLOW: news  -  BLUE: live images  -  RED/EXIT: close"),
        ]),
        "AstroCalendar": (_("Astronomical calendar"), [
            _("The month at a glance: every day shows the Moon (% lit) and up to two events. The green frame is the selected day, today's number is yellow."),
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
            _("The box at the bottom explains the selected event."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose an event  -  OK: open that day"),
            _("GREEN: filter by type (all, Moon, planets, meteors, eclipses and seasons)"),
        ]),
        "AstroDetail": (_("Object details"), [
            _("Where to look now and at the best time of the night, rise/transit/set, magnitude, distance, phase, constellation and a short description."),
            _("Tip: a fist at arm's length covers about 10 degrees of sky."),
            "",
            _("KEYS"),
            _("UP/DOWN: scroll  -  OK/EXIT: back"),
        ]),
        "AstroSolar": (_("Solar system"), [
            _("Map on the left with the Sun in the centre, list on the right with icon, details and an eye: green = visible tonight, red = not visible."),
            _("Green lines go from the Earth to the planets you can see; red dashed lines to those too close to the Sun. The blue sector is the night side of the Earth."),
            "",
            _("ZOOM (number keys 1-8 or CH+/CH-)"),
            _("5 = the whole planetary system (start). 4, 3, 2, 1 = wider: Pluto, Kuiper belt, heliopause and Voyager probes, Oort cloud and Sedna."),
            _("6, 7, 8 = closer: up to Jupiter, inner planets, close-up. From zoom 6 the map follows the object chosen in the list."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose an object (the map centres on it from zoom 6)"),
            _("LEFT/RIGHT: one day back / forward"),
            _("OK: navigation mode - the arrows move the map; OK again to go back to the list"),
            _("INFO: Earth-Moon system, then the whole Earth"),
            _("GREEN: now  -  YELLOW: play/pause the animation  -  BLUE: animation speed"),
        ]),
        "AstroSat": (_("Satellites"), [
            _("Passes of the ISS, the Chinese station Tiangong and the Hubble telescope over your position in the next 3 days."),
            _("A pass is visible when the satellite is lit by the Sun while your sky is dark: usually in the first hours after sunset or before dawn."),
            _("The text below tells you where it appears, how high it climbs, where it disappears and how bright it is."),
            "",
            _("KEYS"),
            _("GREEN: only visible passes / all passes"),
            _("YELLOW: where the ISS is right now"),
            _("Alerts before each visible pass can be enabled in the setup."),
        ]),
        "AstroDeepSky": (_("Deep sky tonight (Messier)"), [
            _("The 110 objects of the Messier catalogue that rise above 20 degrees in tonight's dark hours: galaxies, star clusters and nebulae, best ones first."),
            _("For each object: best time, direction, height, magnitude and the instrument you need (naked eye, binoculars, small telescope)."),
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
        "AstroPlanner": (_("Plan of the evening"), [
            _("A ready-made programme for tonight: what to look at and when, in order of time, chosen for your instrument and the quality of your sky."),
            _("Planets, the Moon and the best Messier objects are placed when they are high; satellite passes and sky events keep their exact time."),
            "",
            _("KEYS"),
            _("GREEN: instrument (naked eye, binoculars, telescope)"),
            _("YELLOW: plan from sunset / from now"),
            _("OK on a deep-sky object: details and photos"),
        ]),
        "AstroComets": (_("Bright comets"), [
            _("Comets brighter than magnitude 12, computed from the orbital elements of the Minor Planet Center (updated every day)."),
            _("For each comet: magnitude, distance, best time and direction tonight, days to perihelion and the instrument you need."),
            _("Comet brightness is hard to predict: a comet can be brighter or fainter than expected."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose  -  OK: NASA photos"),
        ]),
        "AstroTelescope": (_("My instrument"), [
            _("Enter your telescope (aperture, focal length, eyepieces) and binoculars: AstroSky calculates magnification, true field, exit pupil, faintest star and resolving power."),
            _("Sky quality: Bortle 1 is a perfectly dark sky, 9 is a city centre. 'Automatic' reads it from the world light-pollution atlas for your position."),
            _("The instrument and the sky quality decide which objects the plan of the evening and the deep-sky list suggest."),
            "",
            _("KEYS"),
            _("LEFT/RIGHT or numbers: change a value  -  GREEN: save  -  RED: cancel"),
        ]),
        "AstroMoonMap": (_("Moon map"), [
            _("The Moon with the main seas, craters and the Apollo landing sites, and the shadow of tonight's phase."),
            _("Yellow names are near the terminator, where long shadows make craters and mountains stand out: the best targets tonight. Green = lit, grey = in the dark."),
            "",
            _("KEYS"),
            _("LEFT/RIGHT or YELLOW/BLUE: one day back / forward  -  GREEN: today"),
        ]),
        "AstroLaunches": (_("Rocket launches"), [
            _("The next rocket launches in the world with a live countdown, rocket, launch pad, orbit and mission."),
            "",
            _("KEYS"),
            _("OK: details and picture  -  YELLOW: today in space history"),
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
        "AstroEclipses": (_("Eclipses"), [
            _("Solar and lunar eclipses of the next 5 years, with their type and whether you can see them from your position."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose  -  OK: local times, magnitude and globe"),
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
            "",
            _("KEYS"),
            _("GREEN: next image (aurora oval, Sun, CMEs)  -  UP/DOWN: scroll"),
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
        "AstroPhotos": (_("Live images"), [
            _("Pictures updated by the observatories every few minutes: the Sun in different wavelengths (SDO), coronal mass ejections (SOHO) and the aurora forecast."),
            "",
            _("KEYS"),
            _("UP/DOWN: choose  -  GREEN: reload"),
        ]),
        "AstroSetup": (_("Setup"), [
            _("Your position is used for every calculation. For the best precision enter the coordinates of your observing place (for example from Google Maps: right click > copy coordinates)."),
            "",
            _("KEYS"),
            _("YELLOW: search a city  -  BLUE: detect the position from internet"),
            _("GREEN: save  -  RED: cancel"),
        ]),
        "AstroLog": (_("Debug log"), [
            _("Errors and failed downloads, newest first. Send this file to the developer when something does not work."),
            "",
            _("KEYS"),
            _("UP/DOWN: scroll  -  OK/EXIT: back"),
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
        title, lines = pg[k]
        out.append(u"★ " + title.upper())
        out.extend(lines)
        out.append("")
    return "\n".join(out)
