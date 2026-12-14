# -*- coding: utf-8 -*-
"""Constellation figures (J2000): star positions (RA h, Dec deg) and lines."""
from __future__ import division

import math

from . import astro_calc as A

S = {
    "Betelgeuse": (5.919, 7.407), "Bellatrix": (5.419, 6.350), "Mintaka": (5.533, -0.299),
    "Alnilam": (5.604, -1.202), "Alnitak": (5.679, -1.943), "Saiph": (5.796, -9.670),
    "Rigel": (5.242, -8.202), "Meissa": (5.585, 9.934),
    "Dubhe": (11.062, 61.751), "Merak": (11.031, 56.382), "Phecda": (11.897, 53.695),
    "Megrez": (12.257, 57.033), "Alioth": (12.900, 55.960), "Mizar": (13.399, 54.925), "Alkaid": (13.792, 49.313),
    "Caph": (0.153, 59.150), "Schedar": (0.675, 56.537), "Navi": (0.945, 60.717),
    "Ruchbah": (1.430, 60.235), "Segin": (1.907, 63.670),
    "Deneb": (20.690, 45.280), "Sadr": (20.370, 40.257), "Albireo": (19.512, 27.960),
    "Gienah": (20.770, 33.970), "DeltaCyg": (19.750, 45.131),
    "Vega": (18.616, 38.784), "ZetaLyr": (18.746, 37.605), "Sheliak": (18.835, 33.363),
    "Sulafat": (18.982, 32.690), "DeltaLyr": (18.908, 36.899),
    "Regulus": (10.140, 11.967), "EtaLeo": (10.122, 16.763), "Algieba": (10.333, 19.842),
    "ZetaLeo": (10.278, 23.417), "MuLeo": (9.880, 26.007), "EpsLeo": (9.764, 23.774),
    "Denebola": (11.818, 14.572), "Zosma": (11.235, 20.524), "Chertan": (11.237, 15.430),
    "Antares": (16.490, -26.432), "Dschubba": (16.006, -22.622), "Acrab": (16.091, -19.806),
    "PiSco": (15.981, -26.114), "TauSco": (16.598, -28.216), "EpsSco": (16.836, -34.293),
    "MuSco": (16.864, -38.047), "ZetaSco": (16.910, -42.36), "EtaSco": (17.203, -43.239),
    "ThetaSco": (17.622, -42.998), "IotaSco": (17.793, -40.127), "KappaSco": (17.708, -39.03),
    "Shaula": (17.560, -37.104),
    "Castor": (7.577, 31.888), "Pollux": (7.755, 28.026), "Alhena": (6.629, 16.399),
    "Mebsuta": (6.732, 25.131), "Tejat": (6.383, 22.514), "Wasat": (7.335, 21.982),
    "Aldebaran": (4.599, 16.509), "Elnath": (5.438, 28.608), "ZetaTau": (5.627, 21.143),
    "Theta2Tau": (4.478, 15.871), "GammaTau": (4.330, 15.628), "Delta1Tau": (4.382, 17.543), "EpsTau": (4.477, 19.180),
    "Sirius": (6.752, -16.716), "Mirzam": (6.378, -17.956), "Wezen": (7.140, -26.393),
    "Adhara": (6.977, -28.972), "Aludra": (7.402, -29.303),
    "Alpheratz": (0.140, 29.090), "Scheat": (23.063, 28.083), "Markab": (23.079, 15.205), "Algenib": (0.220, 15.184),
    "Arcturus": (14.261, 19.182), "Izar": (14.750, 27.074), "Seginus": (14.535, 38.308),
    "Nekkar": (15.032, 40.391), "DeltaBoo": (15.258, 33.315), "RhoBoo": (14.530, 30.371), "EtaBoo": (13.911, 18.398),
    "Altair": (19.846, 8.868), "Tarazed": (19.771, 10.613), "Alshain": (19.922, 6.407),
    "Polaris": (2.530, 89.264), "Kochab": (14.845, 74.156), "Pherkad": (15.345, 71.834),
    "DeltaUMi": (17.537, 86.586), "EpsUMi": (16.766, 82.037), "ZetaUMi": (15.734, 77.794), "EtaUMi": (16.292, 75.755),
    "Capella": (5.278, 45.998), "Menkalinan": (5.992, 44.948), "ThetaAur": (5.995, 37.213),
    "IotaAur": (4.950, 33.166), "EpsAur": (5.033, 43.823),
}

# name, label star, polylines
FIGURES = (
    ("Orion", "Alnilam", (("Meissa", "Betelgeuse", "Alnitak", "Alnilam", "Mintaka", "Bellatrix", "Meissa"),
                          ("Alnitak", "Saiph"), ("Mintaka", "Rigel"))),
    ("Ursa Major", "Megrez", (("Dubhe", "Merak", "Phecda", "Megrez", "Dubhe"),
                              ("Megrez", "Alioth", "Mizar", "Alkaid"))),
    ("Cassiopeia", "Navi", (("Caph", "Schedar", "Navi", "Ruchbah", "Segin"),)),
    ("Cygnus", "Sadr", (("Deneb", "Sadr", "Albireo"), ("Gienah", "Sadr", "DeltaCyg"))),
    ("Lyra", "Sheliak", (("Vega", "ZetaLyr", "Sheliak", "Sulafat", "DeltaLyr", "ZetaLyr"),)),
    ("Leo", "Zosma", (("Regulus", "EtaLeo", "Algieba", "ZetaLeo", "MuLeo", "EpsLeo"),
                      ("Algieba", "Zosma", "Denebola", "Chertan", "Regulus"), ("Zosma", "Chertan"))),
    ("Scorpius", "TauSco", (("Acrab", "Dschubba", "PiSco"), ("Dschubba", "Antares", "TauSco", "EpsSco", "MuSco",
                                                              "ZetaSco", "EtaSco", "ThetaSco", "IotaSco", "KappaSco", "Shaula"))),
    ("Gemini", "Mebsuta", (("Castor", "Mebsuta", "Tejat"), ("Pollux", "Wasat", "Alhena"), ("Castor", "Pollux"))),
    ("Taurus", "Delta1Tau", (("Aldebaran", "ZetaTau"), ("EpsTau", "Elnath"),
                             ("GammaTau", "Delta1Tau", "EpsTau"), ("GammaTau", "Theta2Tau", "Aldebaran"))),
    ("Canis Major", "Wezen", (("Mirzam", "Sirius", "Wezen", "Adhara"), ("Wezen", "Aludra"))),
    ("Pegasus", "Markab", (("Alpheratz", "Scheat", "Markab", "Algenib", "Alpheratz"),)),
    ("Bootes", "RhoBoo", (("Arcturus", "RhoBoo", "Seginus", "Nekkar", "DeltaBoo", "Izar", "Arcturus"), ("Arcturus", "EtaBoo"))),
    ("Aquila", "Altair", (("Tarazed", "Altair", "Alshain"),)),
    ("Ursa Minor", "ZetaUMi", (("Polaris", "DeltaUMi", "EpsUMi", "ZetaUMi", "Kochab", "Pherkad", "EtaUMi", "ZetaUMi"),)),
    ("Auriga", "ThetaAur", (("Capella", "Menkalinan", "ThetaAur", "Elnath", "IotaAur", "EpsAur", "Capella"),)),
)


def render_lines(path, ts, lat, lon, size=320, dome=640, R=300.0, tracks=None):
    """Constellation lines for the sky dome as a transparent PNG.
    Returns [(name, x, y)] label positions (dome coordinates) for figures above the horizon."""
    from .solar_draw import Canvas
    d = A.day_number(ts)
    c = dome / 2.0
    pos = {}
    for k, (ra, dec) in S.items():
        alt, az = A.alt_az(ra * 15.0, dec, d, lat, lon)
        if alt > -2:
            r = R * (90.0 - max(alt, 0)) / 90.0
            pos[k] = (c - r * math.sin(math.radians(az)), c - r * math.cos(math.radians(az)), alt)
    cv = Canvas(size, dome)
    labels = []
    for name, lab, lines in FIGURES:
        drawn = False
        for pl in lines:
            for a, b in zip(pl, pl[1:]):
                if a in pos and b in pos:
                    cv.line(pos[a][0], pos[a][1], pos[b][0], pos[b][1], (110, 140, 210, 170))
                    drawn = True
        if drawn and lab in pos and pos[lab][2] > 8:
            labels.append((name, pos[lab][0], pos[lab][1]))
    # satellite tracks and marked objects: (label, [(alt, az), ...], rgba)
    for label, pts, col in tracks or ():
        xy = [(c - R * (90.0 - max(a, 0)) / 90.0 * math.sin(math.radians(z)),
               c - R * (90.0 - max(a, 0)) / 90.0 * math.cos(math.radians(z))) for a, z in pts if a > -1]
        if len(xy) == 1:
            x, y = xy[0]
            for k in range(0, 360, 10):  # small circle marker
                cv.line(x + 11 * math.cos(math.radians(k)), y + 11 * math.sin(math.radians(k)),
                        x + 11 * math.cos(math.radians(k + 10)), y + 11 * math.sin(math.radians(k + 10)), col, width=2)
            labels.insert(0, (label, x + 6, y - 2))
        elif len(xy) > 1:
            cv.poly(xy, col, dash=5, width=2)
            k = len(xy) // 2
            labels.insert(0, (label, xy[k][0], xy[k][1]))
    cv.save(path)
    return labels
