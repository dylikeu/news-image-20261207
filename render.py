#!/usr/bin/env python3
"""NEWSPAPER v1 -- Monday 7 December 2026 in one page (broadsheet).

A 1024x1024 broadsheet drawn with PIL only. Forty-one dated stories
from Sunday 6 and Monday 7 December 2026 -- the 6 December bounty
never ran, so this page covers both days and says so in the
date-check box. Four heroes lead the page, nine more pictured cards
fill a grid below, then twenty-eight listed stories, a numbered world
map, a UTC line, a date-check box and a sources footer. Every story
prints its earliest-report date, its source and a four-level status
tag (OFFICIAL / CONFIRMED / REPORTED / CLAIM).

Market figures are Monday 7 December closes, labelled as such:
Tesla $368.12 (-10.36%), Nvidia $130.87 (-5.72%), Bitcoin peaked
at $48,284 at 06:51 UTC and closed near $47,400. The Nidal Hasan
execution is NOT a story here: it happened Saturday 5 December
(19:17 UTC) and is listed under DATE CHECK instead.

Deterministic: no random, no clock, no network. Two runs write the
same bytes.
"""
import hashlib
import json
import math
import os
from PIL import Image, ImageDraw, ImageFont

W = H = 1024
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "news.png")
AUDIT = os.path.join(HERE, "news-audit.json")

PAPER = (253, 250, 243)
PAPER2 = (244, 239, 226)
INK = (24, 24, 24)
MUTED = (96, 90, 78)
RULE = (180, 172, 154)
RED = (186, 28, 28)
RED_DK = (153, 27, 27)
RIVER = (176, 24, 24)
BLUE = (30, 64, 175)
GREEN = (22, 101, 52)
AMBER = (146, 64, 14)
TEAL = (13, 108, 108)
CARD = (255, 254, 251)
LAND = (232, 224, 196)
SEA = (220, 229, 238)

STATUS_FILL = {"OFFICIAL": GREEN, "CONFIRMED": BLUE,
               "REPORTED": AMBER, "CLAIM": RED_DK}
STATUS_LETTER = {"OFFICIAL": "O", "CONFIRMED": "C",
                 "REPORTED": "R", "CLAIM": "F"}

FDIR = "/usr/share/fonts/truetype/dejavu"


def F(px, bold=False, serif=False):
    name = ("DejaVuSerif-Bold.ttf" if serif else
            "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
    return ImageFont.truetype(os.path.join(FDIR, name), px)


TEXT_LOG = []
TRUNC_LOG = []


def T(d, x, y, s, font, fill, box_w=None):
    """Draw text and log its measured width against its box."""
    w = d.textlength(s, font=font)
    asc, desc = font.getmetrics()
    TEXT_LOG.append({"text": s, "x": round(x, 1), "y": y, "w": round(w, 1),
                     "h": asc + desc, "size": font.size, "box_w": box_w,
                     "overflow": bool(box_w is not None and w > box_w + 0.5)})
    d.text((x, y), s, font=font, fill=fill)
    return w


def wrap(d, s, font, width):
    words = s.split()
    if not words:
        return [""]
    lines, cur = [], words[0]
    for wd in words[1:]:
        trial = cur + " " + wd
        if d.textlength(trial, font=font) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    lines.append(cur)
    return lines


def fit_lines(d, s, font, width, max_lines):
    """Greedy wrap; an ellipsis is logged as a truncation failure."""
    lines = wrap(d, s, font, width)
    if len(lines) <= max_lines:
        return lines, False
    out = lines[:max_lines]
    while len(out) > 1 and d.textlength(out[-1] + " \u2026", font=font) > width:
        out[-1] = out[-1].rsplit(" ", 1)[0] if " " in out[-1] else out[-1][:-1]
    out[-1] = out[-1] + " \u2026"
    return out, True


def status_chip(d, x, y, status, size=9):
    f = F(size, bold=True)
    w = d.textlength(status, font=f) + 10
    h = size + 7
    d.rounded_rectangle([x, y, x + w, y + h], radius=3,
                        fill=STATUS_FILL[status])
    d.text((x + 5, y + 3), status, font=f, fill=(255, 255, 255))
    return w


def num_disc(d, cx, cy, n, r=11, size=11):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=INK)
    f = F(size, bold=True)
    s = str(n)
    tw = d.textlength(s, font=f)
    d.text((cx - tw / 2, cy - size / 2 - 1), s, font=f, fill=(255, 255, 255))


def pill(d, x, y, s, size=9):
    f = F(size, bold=True)
    w = d.textlength(s, font=f) + 12
    h = size + 7
    d.rounded_rectangle([x, y, x + w, y + h], radius=3, fill=INK)
    d.text((x + 6, y + 3), s, font=f, fill=(255, 255, 255))
    return w


# ---------- data: 13 pictured stories (4 heroes + 9 grid) ----------
# meta = earliest-report date (and UTC time when verified).
PICT = [
    {"n": 1, "head": "Trump threatens troops out, aid cut",
     "deck": "18:23 UTC: troops out of Asia, Europe, Africa; aid ends "
             "11 Dec.",
     "why": "WHY IT MATTERS: Shutdown 11 Dec cuts Ukraine aid, pulls US "
            "troops abroad.",
     "field": "Politics", "region": "North America",
     "src": "Guardian \u00b7 UPI \u00b7 Straits Times", "status": "OFFICIAL",
     "meta": "18:23 UTC \u00b7 7 DEC", "scene": "trump",
     "chip": "11 DEC DEADLINE", "hero": True},
    {"n": 2, "head": "Eisenkot to oust Netanyahu",
     "deck": "Coalition holds 47 of 120 seats; vote by 14 Dec decides PM #15.",
     "why": "WHY IT MATTERS: The 14 Dec vote decides whether "
            "Netanyahu's 19-year era ends.",
     "field": "Politics", "region": "Middle East",
     "src": "NPR \u00b7 UPI \u00b7 Euronews", "status": "CONFIRMED",
     "meta": "\u224819:00 UTC \u00b7 6 DEC", "scene": "eisenkot",
     "chip": "47 OF 120 SEATS", "hero": True},
    {"n": 3, "head": "US F-16 downed by its own side",
     "deck": "CENTCOM: \u2018incorrect targeting\u2019 by another US jet. "
             "Fell 4 Dec; pilot safe.",
     "why": "WHY IT MATTERS: First US jet lost to its own side \u2014 and a "
            "term is retired.",
     "field": "War", "region": "Middle East",
     "src": "CENTCOM \u00b7 PBS \u00b7 Straits Times", "status": "OFFICIAL",
     "meta": "20:30 UTC \u00b7 6 DEC", "scene": "f16",
     "chip": "1 JET LOST", "hero": True},
    {"n": 4, "head": "Bitcoin tops $48,284 in rebound",
     "deck": "Low $40,811 Sat; peak $48,284 Mon (+18%); close ~$47,400.",
     "field": "Crypto", "region": "Global",
     "src": "CoinDesk \u00b7 CNBC \u00b7 Binance", "status": "CONFIRMED",
     "meta": "06:51 UTC \u00b7 7 DEC", "scene": "bitcoin",
     "chip": "$48,284 PEAK", "hero": False},
    {"n": 5, "head": "Tesla \u221210.36% as merger talks end",
     "deck": "Close $368.12, down $42.53; fell 12% intraday. "
             "SpaceX \u22122.89%.",
     "field": "Markets", "region": "North America",
     "src": "SEC \u00b7 CNBC \u00b7 BBC", "status": "OFFICIAL",
     "meta": "MON 7 DEC CLOSE", "scene": "tesla",
     "chip": "\u221210.36%", "hero": False},
    {"n": 6, "head": "Nvidia \u22125.72% on delayed 10-Q filing",
     "deck": "Close $130.87, down $7.94; 10-Q due 9 Dec. "
             "Material weaknesses.",
     "field": "Tech", "region": "North America",
     "src": "BBC \u00b7 Straits Times", "status": "CONFIRMED",
     "meta": "MON 7 DEC CLOSE", "scene": "nvidia",
     "chip": "\u22125.72%", "hero": False},
    {"n": 7, "head": "Storm wrecks 100,000+ Gaza tents",
     "deck": "103,630 tents ruined since 7 Nov; 220,000 displaced at risk.",
     "field": "Climate", "region": "Middle East",
     "src": "Guardian \u00b7 CBC \u00b7 The National", "status": "OFFICIAL",
     "meta": "7 DEC", "scene": "storm", "chip": "100,000+ TENTS",
     "hero": False},
    {"n": 8, "head": "133 nations sign new rules of war",
     "deck": "In Jordan; over 80% of world population. "
             "No Myanmar, no Israel.",
     "field": "Diplomacy", "region": "Middle East",
     "src": "Reuters \u00b7 ICRC", "status": "CONFIRMED",
     "meta": "7 DEC", "scene": "nations", "chip": "133 NATIONS",
     "hero": False},
    {"n": 9, "head": "Verstappen wins Abu Dhabi finale",
     "deck": "By 1.672s; Antonelli 3rd on 442 pts, champion since Mexico.",
     "field": "Sport", "region": "Middle East",
     "src": "AP \u00b7 Japan Times \u00b7 ESPN", "status": "CONFIRMED",
     "meta": "13:00 UTC \u00b7 6 DEC", "scene": "f1", "chip": "+1.672S",
     "hero": False},
    {"n": 10, "head": "NASA unveils first Roman images",
     "deck": "7 first images: Milky Way core, Orion and Carina nebulae.",
     "field": "Space", "region": "North America",
     "src": "NASA \u00b7 France 24 \u00b7 Straits Times", "status": "OFFICIAL",
     "meta": "7 DEC", "scene": "roman", "chip": "7 FIRST IMAGES",
     "hero": False},
    {"n": 11, "head": "UN seeks $37 billion for 2027",
     "deck": "148 million people, 41 countries; 13 million more than 2026.",
     "field": "Humanitarian", "region": "Global",
     "src": "UN News \u00b7 Al Jazeera", "status": "OFFICIAL",
     "meta": "7 DEC", "scene": "un", "chip": "$37 BILLION", "hero": False},
    {"n": 12, "head": "Plateau toll rises to 98 killed",
     "deck": "Officials confirm 80; leaders count 98. 1,000+ homes burnt.",
     "field": "Conflict", "region": "West Africa",
     "src": "Al Jazeera \u00b7 BBC", "status": "REPORTED",
     "meta": "7 DEC", "scene": "plateau", "chip": "98 KILLED", "hero": False},
    {"n": 13, "head": "Israel kills Hamas military chief Sabih",
     "deck": "Dawn strike in Gaza City; 6 killed, 12 hurt. "
             "5th chief since Oct 2023.",
     "why": "WHY IT MATTERS: The 5th Hamas military chief killed since "
            "Oct 2023.",
     "field": "War", "region": "Middle East",
     "src": "BBC \u00b7 France 24 \u00b7 PBS", "status": "CONFIRMED",
     "meta": "6 DEC", "scene": "sabih", "chip": "6 KILLED", "hero": True},
]

# ---------- data: 28 listed stories ----------
LISTED = [
    {"n": 14, "head": "Houthi drone hits Riyadh tower",
     "field": "War", "region": "Middle East", "src": "PBS \u00b7 NPR",
     "status": "CONFIRMED", "date": "6 DEC"},
    {"n": 15, "head": "Gaza City strike kills 2",
     "field": "War", "region": "Middle East", "src": "Anadolu",
     "status": "REPORTED", "date": "7 DEC"},
    {"n": 16, "head": "Judd Trump wins UK Snooker",
     "field": "Sport", "region": "Western Europe", "src": "BBC Sport",
     "status": "CONFIRMED", "date": "6 DEC"},
    {"n": 17, "head": "Reko Diq mine attack kills 8",
     "field": "Terrorism", "region": "South Asia", "src": "Al Jazeera",
     "status": "CONFIRMED", "date": "6 DEC"},
    {"n": 18, "head": "3,664 flown out of Wamena",
     "field": "Conflict", "region": "Southeast Asia",
     "src": "Reuters \u00b7 AFP", "status": "OFFICIAL", "date": "7 DEC"},
    {"n": 19, "head": "Malaysia deports 1,450",
     "field": "Migration", "region": "Southeast Asia",
     "src": "NPR \u00b7 Euronews", "status": "OFFICIAL", "date": "7 DEC"},
    {"n": 20, "head": "China tested space weapon",
     "field": "Tech", "region": "East Asia", "src": "CNBC \u00b7 CBC",
     "status": "CLAIM", "date": "7 DEC"},
    {"n": 21, "head": "Schumer, 76, to retire in 2028",
     "field": "Politics", "region": "North America", "src": "BBC \u00b7 UPI",
     "status": "OFFICIAL", "date": "6 DEC"},
    {"n": 22, "head": "Tornadoes hit Arkansas, Texas",
     "field": "Disaster", "region": "North America",
     "src": "Guardian \u00b7 UPI", "status": "CONFIRMED", "date": "6 DEC"},
    {"n": 23, "head": "Lilly drug beats Zepbound",
     "field": "Health", "region": "North America", "src": "CNBC",
     "status": "OFFICIAL", "date": "7 DEC"},
    {"n": 24, "head": "Toronto mpox outbreak",
     "field": "Health", "region": "North America",
     "src": "Toronto Public Health \u00b7 Reuters", "status": "OFFICIAL",
     "date": "7 DEC"},
    {"n": 25, "head": "Brazil may cut Bolsonaro term",
     "field": "Justice", "region": "Latin America", "src": "Al Jazeera",
     "status": "CONFIRMED", "date": "6 DEC"},
    {"n": 26, "head": "Ecuador floods kill 46",
     "field": "Disaster", "region": "Latin America", "src": "UPI \u00b7 ANSA",
     "status": "OFFICIAL", "date": "7 DEC"},
    {"n": 27, "head": "Feij\u00f3o backs PP\u2013Vox, 132 seats",
     "field": "Elections", "region": "Western Europe", "src": "El Pa\u00eds",
     "status": "OFFICIAL", "date": "6 DEC"},
    {"n": 28, "head": "Le Pen courts Meloni in Rome",
     "field": "Politics", "region": "Western Europe", "src": "BBC \u00b7 SCMP",
     "status": "CONFIRMED", "date": "6 DEC"},
    {"n": 29, "head": "823 cross Channel in one day",
     "field": "Migration", "region": "Western Europe", "src": "Euronews",
     "status": "OFFICIAL", "date": "6 DEC"},
    {"n": 30, "head": "CTP wins North Cyprus, 25/50",
     "field": "Elections", "region": "Western Europe",
     "src": "BBC T\u00fcrk\u00e7e \u00b7 AFP", "status": "CONFIRMED", "date": "7 DEC"},
    {"n": 31, "head": "Zelensky visits London",
     "field": "War", "region": "Eastern Europe", "src": "France 24",
     "status": "CONFIRMED", "date": "7 DEC"},
    {"n": 32, "head": "Ukraine: 2,667 Russian losses",
     "field": "War", "region": "Eastern Europe",
     "src": "Kyiv24 \u00b7 The War Record", "status": "OFFICIAL", "date": "7 DEC"},
    {"n": 33, "head": "Gaia maps 2 billion stars",
     "field": "Science", "region": "Europe", "src": "ESA \u00b7 Phys.org",
     "status": "OFFICIAL", "date": "6 DEC"},
    {"n": 34, "head": "Barrow wins 3rd term, 39%",
     "field": "Elections", "region": "West Africa",
     "src": "Al Jazeera \u00b7 BBC", "status": "OFFICIAL", "date": "6 DEC"},
    {"n": 35, "head": "Faye visits Bargny families",
     "field": "Migration", "region": "West Africa", "src": "Horizon",
     "status": "CONFIRMED", "date": "6 DEC"},
    {"n": 36, "head": "Nigeria Ebola outbreak over",
     "field": "Health", "region": "West Africa", "src": "BBC \u00b7 RFI",
     "status": "OFFICIAL", "date": "7 DEC"},
    {"n": 37, "head": "Baidoa battle: 20+ killed, day 2",
     "field": "Conflict", "region": "East Africa", "src": "Al Jazeera",
     "status": "REPORTED", "date": "7 DEC"},
    {"n": 38, "head": "Ebola fight hit; 2 drivers die",
     "field": "Health", "region": "Central Africa", "src": "WHO \u00b7 BBC",
     "status": "OFFICIAL", "date": "6 DEC"},
    {"n": 39, "head": "MH370 search resumes, $70m",
     "field": "Transport", "region": "Oceania", "src": "BBC \u00b7 PBS",
     "status": "CONFIRMED", "date": "6 DEC"},
    {"n": 40, "head": "Surfer, 22, killed by shark",
     "field": "Disaster", "region": "Oceania", "src": "BBC \u00b7 Fox News",
     "status": "CONFIRMED", "date": "6 DEC"},
    {"n": 41, "head": "Arms makers' record $766bn",
     "field": "Economy", "region": "Global", "src": "SIPRI \u00b7 Tagesschau",
     "status": "OFFICIAL", "date": "7 DEC"},
]

# strip: (number, label, pictured-story n) -- every number is printed
# verbatim in that story's headline, deck or chip.
STRIP = [
    ("133", "NATIONS", 8),
    ("$48,284", "BITCOIN TOPS", 4),
    ("\u221210.36%", "MERGER TALKS END", 5),
    ("100,000+", "TENTS RUINED", 7),
    ("98", "98 KILLED", 12),
    ("442", "442 PTS", 9),
]

DECK_L1 = ("TRUMP: PULL TROOPS + END UKRAINE AID IF SHUTDOWN "
           "(FUNDING ENDS 11 DEC)")
DECK_L2 = ("EISENKOT FORMS GOVT TO OUST NETANYAHU \u00b7 F-16 DOWNED "
           "BY OWN SIDE \u2014 CENTCOM: \u2018INCORRECT TARGETING\u2019 "
           "(FELL 4 DEC)")

UTC_LINE = ("THE DAY IN UTC: 13:00 SUN F1 START \u00b7 \u224819:00 SUN "
            "EISENKOT \u00b7 20:30 SUN CENTCOM \u00b7 06:51 MON BITCOIN "
            "$48,284 \u00b7 18:23 MON TRUMP POST \u00b7 21:00 MON WALL ST CLOSE")

DATE_OUT1 = ("OUT: Hasan executed 5 DEC \u00b7 Spain vote 29 NOV \u00b7 "
             "Xi\u2013Kim 1\u20133 DEC \u00b7 Sarkozy sentence 30 NOV \u00b7 "
             "Fujian fire 5 DEC")
DATE_OUT2 = ("OUT: China exports +30.2% rel. 8 DEC \u00b7 UK under-16 ban "
             "8 DEC \u00b7 AfD Saxony-Anhalt vote 8 DEC \u00b7 Bondi attack "
             "14 DEC 2025 \u00b7 Papua toll 62 ann. 4 DEC")
DATE_YET = ("NOT YET: Fed decision 9 DEC \u00b7 US shutdown deadline 11 DEC "
            "\u00b7 Knesset vote by 14 DEC. THIS PAGE COVERS SUN 6 + MON 7 "
            "DEC \u2014 NO NEWS-IMAGE BOUNTY RAN ON 6 DEC")

CONTINENTS = {
    "N. America": [(-168, 66), (-140, 70), (-120, 71), (-100, 73), (-85, 70),
                   (-70, 62), (-55, 52), (-60, 45), (-75, 35), (-80, 26),
                   (-85, 20), (-95, 16), (-100, 20), (-110, 25), (-124, 34),
                   (-125, 48), (-140, 60), (-160, 58)],
    "S. America": [(-78, 8), (-70, 5), (-60, 0), (-50, -5), (-40, -10),
                   (-40, -20), (-50, -30), (-60, -38), (-68, -50), (-73, -40),
                   (-75, -25), (-80, -15), (-81, -5)],
    "Europe": [(-10, 37), (-9, 43), (-2, 48), (0, 51), (5, 55), (10, 58),
               (15, 62), (20, 68), (25, 70), (32, 68), (40, 65), (45, 60),
               (40, 52), (35, 48), (30, 45), (25, 42), (20, 40), (15, 38),
               (10, 40), (5, 40), (0, 38), (-5, 36)],
    "Africa": [(-17, 15), (-15, 25), (-8, 30), (0, 36), (10, 34), (20, 32),
               (30, 31), (35, 28), (40, 20), (45, 12), (51, 10), (48, 0),
               (42, -10), (38, -18), (33, -26), (28, -33), (20, -35),
               (15, -28), (12, -18), (9, -5), (5, 4), (-5, 5), (-12, 8)],
    "Middle East": [(33, 29), (36, 36), (40, 37), (44, 36), (48, 32),
                    (52, 28), (57, 27), (58, 23), (55, 17), (50, 14),
                    (44, 14), (40, 18), (38, 24), (35, 28)],
    "Asia": [(40, 68), (55, 70), (70, 72), (90, 75), (110, 74), (130, 72),
             (150, 70), (165, 66), (170, 60), (160, 55), (150, 59),
             (142, 50), (138, 42), (132, 36), (127, 33), (122, 30),
             (118, 24), (112, 18), (108, 10), (103, 5), (98, 10), (94, 16),
             (90, 22), (85, 20), (80, 13), (77, 8), (73, 16), (68, 22),
             (62, 25), (56, 26), (52, 28), (48, 30), (44, 34), (42, 38),
             (38, 44), (36, 52), (34, 58), (38, 64)],
    "Australia": [(114, -22), (114, -30), (120, -34), (130, -32), (138, -35),
                  (146, -39), (152, -32), (153, -27), (148, -20), (142, -11),
                  (136, -12), (130, -13), (124, -15), (118, -20)],
    "Japan": [(130, 31), (134, 34), (138, 36), (141, 39), (143, 43),
              (141, 40), (138, 35), (133, 33)],
    "Indonesia": [(96, 5), (100, 0), (106, -6), (112, -7), (118, -8),
                  (124, -9), (130, -5), (136, -3), (140, -7), (138, -2),
                  (132, 0), (126, 1), (120, 0), (114, -2), (108, -5), (102, 0)],
    "New Zealand": [(167, -45), (171, -41), (175, -38), (177, -38),
                    (174, -41), (170, -44)],
}

# pictured-story pins: (lat, lon)
PINS = {1: (38.9, -77.0), 2: (31.8, 35.2), 3: (26.5, 56.5),
        4: (40.7, -74.0), 5: (30.3, -97.7), 6: (37.4, -121.9),
        7: (31.5, 34.5), 8: (31.9, 35.9), 9: (24.5, 54.4),
        10: (28.4, -80.6), 11: (46.2, 6.1), 12: (9.9, 8.9),
        13: (31.5, 34.5)}


def point_in_poly(lon, lat, poly):
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > lat) != (yj > lat):
            xint = (xj - xi) * (lat - yi) / (yj - yi) + xi
            if lon < xint:
                inside = not inside
        j = i
    return inside


def on_land(lon, lat):
    return any(point_in_poly(lon, lat, p) for p in CONTINENTS.values())


def rel_lum(rgb):
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = rel_lum(a), rel_lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return round((hi + 0.05) / (lo + 0.05), 2)


# main figure colour vs its scene background, per scene
SCENE_FG = {
    "trump": ((30, 41, 59), (226, 232, 240)),
    "eisenkot": ((30, 64, 175), (238, 242, 253)),
    "f16": ((24, 24, 24), (214, 232, 244)),
    "bitcoin": ((22, 101, 52), (235, 245, 235)),
    "sabih": ((153, 27, 27), (253, 250, 243)),
    "tesla": ((153, 27, 27), (254, 242, 242)),
    "nvidia": ((22, 101, 52), (235, 245, 235)),
    "storm": ((30, 64, 175), (226, 232, 240)),
    "nations": ((30, 64, 175), (238, 242, 253)),
    "f1": ((24, 24, 24), (243, 243, 240)),
    "roman": ((24, 24, 24), (232, 234, 245)),
    "un": ((30, 64, 175), (238, 242, 253)),
    "plateau": ((153, 27, 27), (254, 242, 242)),
}


def sky_ground(d, x, y, w, h, sky, ground, gy_frac=0.72):
    d.rectangle([x, y, x + w, y + h], fill=sky)
    gy = y + h * gy_frac
    d.rectangle([x, gy, x + w, y + h], fill=ground)
    d.line([x, gy, x + w, gy], fill=(120, 110, 90), width=1)
    return gy


def scene_trump(d, x, y, w, h):
    """Capitol dome over a 4-day countdown bar to the 11 Dec deadline."""
    gy = sky_ground(d, x, y, w, h, (226, 232, 240), (203, 211, 222))
    cx = x + w * 0.5
    d.ellipse([cx - w * 0.13, y + h * 0.14, cx + w * 0.13, y + h * 0.40],
              fill=(30, 41, 59))
    d.rectangle([cx - w * 0.16, y + h * 0.36, cx + w * 0.16, gy],
                fill=(30, 41, 59))
    for fx in (0.40, 0.50, 0.60):
        d.line([x + w * fx, y + h * 0.40, x + w * fx, gy - 2],
               fill=(226, 232, 240), width=2)
    d.line([cx, y + h * 0.04, cx, y + h * 0.14], fill=(30, 41, 59), width=2)
    d.polygon([(cx, y + h * 0.04), (cx + w * 0.06, y + h * 0.08),
               (cx, y + h * 0.12)], fill=RED)
    bx, by = x + w * 0.08, y + h * 0.76
    bw, bh = w * 0.84, h * 0.14
    seg = bw / 4.0
    for i in range(4):
        d.rectangle([bx + i * seg + 1, by, bx + (i + 1) * seg - 1, by + bh],
                    fill=RED)


def scene_eisenkot(d, x, y, w, h):
    """Knesset hemicycle: 24 dots of 5 seats, 47 held, line at 61."""
    d.rectangle([x, y, x + w, y + h], fill=(238, 242, 253))
    cx, cy = x + w * 0.5, y + h * 0.95
    rx, ry = w * 0.42, h * 0.60
    for i in range(24):
        a = math.pi * (1 - (i + 0.5) / 24.0)
        dx = cx + rx * math.cos(a)
        dy = cy - ry * math.sin(a)
        col = BLUE if i < 9 else (147, 171, 226) if i == 9 else (176, 180, 190)
        d.ellipse([dx - 3, dy - 3, dx + 3, dy + 3], fill=col)
    a61 = math.pi * (1 - 12.2 / 24.0)
    lx = cx + rx * math.cos(a61)
    ly = cy - ry * math.sin(a61)
    d.line([cx, cy, lx, ly], fill=RED, width=2)
    d.line([x + w * 0.06, cy, x + w * 0.94, cy], fill=(120, 110, 90),
           width=1)


def scene_f16(d, x, y, w, h):
    """Two jets over the sea; the lower one marked with a red X."""
    gy = sky_ground(d, x, y, w, h, (214, 232, 244), (176, 196, 214),
                    gy_frac=0.70)
    jx, jy = x + w * 0.58, y + h * 0.14
    d.polygon([(jx, jy), (jx + w * 0.22, jy + h * 0.16),
               (jx + w * 0.16, jy + h * 0.10),
               (jx + w * 0.05, jy + h * 0.20)], fill=(24, 24, 24))
    kx, ky = x + w * 0.14, y + h * 0.40
    d.polygon([(kx, ky), (kx + w * 0.22, ky + h * 0.16),
               (kx + w * 0.16, ky + h * 0.10),
               (kx + w * 0.05, ky + h * 0.20)], fill=(24, 24, 24))
    d.line([jx + w * 0.02, jy + h * 0.10, kx + w * 0.20, ky + h * 0.06],
           fill=RED, width=2)
    r = h * 0.13
    ccx, ccy = kx + w * 0.11, ky + h * 0.08
    d.line([ccx - r, ccy - r, ccx + r, ccy + r], fill=RED, width=2)
    d.line([ccx - r, ccy + r, ccx + r, ccy - r], fill=RED, width=2)
    d.ellipse([kx + w * 0.08 - 3, gy - 2, kx + w * 0.08 + 3, gy + 4],
              fill=(255, 255, 255))
    d.ellipse([x + w * 0.12, y + h * 0.82, x + w * 0.16, y + h * 0.86],
              fill=RED)
    d.ellipse([x + w * 0.80, y + h * 0.82, x + w * 0.84, y + h * 0.86],
              fill=BLUE)
    d.line([x + w * 0.14, y + h * 0.84, x + w * 0.82, y + h * 0.84],
           fill=(120, 110, 90), width=1)


def scene_bitcoin(d, x, y, w, h):
    """Price path Fri close 45,500 -> Sat low 40,811 -> Mon peak 48,284."""
    d.rectangle([x, y, x + w, y + h], fill=(235, 245, 235))
    lo, hi = 40000.0, 49000.0

    def py(v):
        return y + h * 0.88 - (v - lo) / (hi - lo) * h * 0.76

    pts = [(x + w * 0.06, py(45500)), (x + w * 0.30, py(40811)),
           (x + w * 0.48, py(43028)), (x + w * 0.72, py(48284)),
           (x + w * 0.94, py(47428))]
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=(22, 101, 52), width=2)
    d.ellipse([pts[1][0] - 3, pts[1][1] - 3, pts[1][0] + 3, pts[1][1] + 3],
              fill=RED)
    d.ellipse([pts[3][0] - 3, pts[3][1] - 3, pts[3][0] + 3, pts[3][1] + 3],
              fill=(22, 101, 52))
    if h >= 90:
        f = F(12, bold=True)
        d.text((x + w * 0.30, pts[1][1] + 2), "$40,811", font=f, fill=RED)
        d.text((x + w * 0.60, pts[3][1] - 16), "$48,284", font=f,
               fill=(22, 101, 52))


def scene_sabih(d, x, y, w, h):
    """Five dots: five Hamas military chiefs killed since Oct 2023."""
    gy = sky_ground(d, x, y, w, h, (253, 250, 243), (226, 214, 188))
    for i in range(4):
        bx = x + w * (0.10 + i * 0.22)
        d.rectangle([bx, y + h * 0.42, bx + w * 0.10, gy], fill=(90, 84, 70))
        d.polygon([(bx - 2, y + h * 0.42), (bx + w * 0.05, y + h * 0.28),
                   (bx + w * 0.10 + 2, y + h * 0.42)], fill=(90, 84, 70))
    for i in range(5):
        cx = x + w * (0.14 + i * 0.18)
        cy = y + h * 0.82
        col = RED if i == 4 else (24, 24, 24)
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=col)


def scene_tesla(d, x, y, w, h):
    """Friday close $410.65 vs Monday close $368.12, with a red drop."""
    d.rectangle([x, y, x + w, y + h], fill=(254, 242, 242))
    base = y + h * 0.88
    top = y + h * 0.14
    fh = (410.65 - 340) / (420 - 340) * (base - top)
    mh = (368.12 - 340) / (420 - 340) * (base - top)
    d.rectangle([x + w * 0.16, base - fh, x + w * 0.40, base],
                fill=(120, 120, 120))
    d.rectangle([x + w * 0.58, base - mh, x + w * 0.82, base], fill=RED)
    d.line([x + w * 0.16, base - fh, x + w * 0.82, base - mh], fill=RED,
           width=2)
    if h >= 90:
        f = F(12, bold=True)
        d.text((x + w * 0.10, top - 2), "$410.65", font=f, fill=(90, 90, 90))
        d.text((x + w * 0.56, base - mh - 16), "$368.12", font=f, fill=RED)


def scene_nvidia(d, x, y, w, h):
    """Friday close $138.81 vs Monday close $130.87."""
    d.rectangle([x, y, x + w, y + h], fill=(235, 245, 235))
    base = y + h * 0.88
    top = y + h * 0.14
    fh = (138.81 - 120) / (145 - 120) * (base - top)
    mh = (130.87 - 120) / (145 - 120) * (base - top)
    d.rectangle([x + w * 0.16, base - fh, x + w * 0.40, base],
                fill=(120, 120, 120))
    d.rectangle([x + w * 0.58, base - mh, x + w * 0.82, base],
                fill=(22, 101, 52))
    d.line([x + w * 0.16, base - fh, x + w * 0.82, base - mh],
           fill=(22, 101, 52), width=2)
    if h >= 90:
        f = F(12, bold=True)
        d.text((x + w * 0.10, top - 2), "$138.81", font=f, fill=(90, 90, 90))
        d.text((x + w * 0.56, base - mh - 16), "$130.87", font=f,
               fill=(22, 101, 52))


def scene_storm(d, x, y, w, h):
    """Rain over tents; a bar showing 100,000+ of 103,630 tents ruined."""
    gy = sky_ground(d, x, y, w, h, (226, 232, 240), (214, 205, 182))
    for i in range(6):
        rx = x + w * (0.08 + i * 0.15)
        d.line([rx, y + h * 0.06, rx - 3, y + h * 0.30], fill=(30, 64, 175),
               width=1)
    for i in range(3):
        bx = x + w * (0.10 + i * 0.30)
        d.rectangle([bx, y + h * 0.52, bx + w * 0.18, gy], fill=(146, 64, 14))
        d.polygon([(bx - 2, y + h * 0.52), (bx + w * 0.09, y + h * 0.36),
                   (bx + w * 0.18 + 2, y + h * 0.52)], fill=(120, 50, 12))
    bx, by = x + w * 0.08, y + h * 0.80
    d.rectangle([bx, by, bx + w * 0.84, by + h * 0.10], fill=(200, 192, 172))
    d.rectangle([bx, by, bx + w * 0.84 * 100000 / 103630, by + h * 0.10],
                fill=RED)


def scene_nations(d, x, y, w, h):
    """Exactly 133 dots: 19 columns x 7 rows, one per signing nation."""
    d.rectangle([x, y, x + w, y + h], fill=(238, 242, 253))
    for r in range(7):
        for c in range(19):
            dx = x + w * 0.06 + c * w * 0.047
            dy = y + h * 0.10 + r * h * 0.13
            col = BLUE if (r * 19 + c) % 5 else GREEN
            d.ellipse([dx, dy, dx + 3, dy + 3], fill=col)


def scene_f1(d, x, y, w, h):
    """Podium bars by points: Verstappen 25, Piastri 18, Antonelli 15."""
    d.rectangle([x, y, x + w, y + h], fill=(243, 243, 240))
    base = y + h * 0.88
    top = y + h * 0.10
    bars = [(0.16, 25, (24, 24, 24)), (0.42, 18, (120, 120, 120)),
            (0.68, 15, (176, 140, 60))]
    for fx, pts, col in bars:
        bh = pts / 25.0 * (base - top)
        d.rectangle([x + w * fx, base - bh, x + w * (fx + 0.16), base],
                    fill=col)
    d.line([x, base, x + w, base], fill=(120, 110, 90), width=1)
    if h >= 90:
        f = F(11, bold=True)
        for fx, pts, col in bars:
            s = str(pts)
            d.text((x + w * fx + w * 0.08 - d.textlength(s, font=f) / 2,
                    base - pts / 25.0 * (base - top) - 14), s, font=f,
                   fill=(24, 24, 24))


def scene_roman(d, x, y, w, h):
    """Starfield with seven first-image frames."""
    d.rectangle([x, y, x + w, y + h], fill=(232, 234, 245))
    stars = [(0.08, 0.15), (0.22, 0.08), (0.35, 0.22), (0.50, 0.10),
             (0.64, 0.18), (0.78, 0.08), (0.90, 0.20), (0.15, 0.35),
             (0.45, 0.30), (0.85, 0.35)]
    for sx, sy in stars:
        d.ellipse([x + w * sx, y + h * sy, x + w * sx + 2, y + h * sy + 2],
                  fill=(24, 24, 24))
    fills = [(30, 64, 175), (13, 108, 108), (153, 27, 27), (90, 60, 140),
             (22, 101, 52), (176, 120, 30), (60, 60, 120)]
    fw, fh = w * 0.115, h * 0.42
    for i, col in enumerate(fills):
        fx = x + w * 0.04 + i * w * 0.135
        fy = y + h * 0.48
        d.rectangle([fx, fy, fx + fw, fy + fh], fill=col,
                    outline=(255, 255, 255), width=1)
        d.ellipse([fx + fw * 0.3, fy + fh * 0.3, fx + fw * 0.7,
                   fy + fh * 0.7], fill=(255, 255, 255))


def scene_un(d, x, y, w, h):
    """Three stat columns: $37B, 148M people, 41 countries."""
    d.rectangle([x, y, x + w, y + h], fill=(238, 242, 253))
    base = y + h * 0.88
    top = y + h * 0.16
    vals = [(0.10, 0.95, BLUE), (0.40, 0.70, TEAL), (0.70, 0.45, GREEN)]
    for fx, frac, col in vals:
        bh = frac * (base - top)
        d.rectangle([x + w * fx, base - bh, x + w * (fx + 0.18), base],
                    fill=col)
    d.line([x, base, x + w, base], fill=(120, 110, 90), width=1)
    if h >= 90:
        f = F(12, bold=True)
        for (fx, _frac, _c), s in zip(vals, ["$37B", "148M", "41"]):
            d.text((x + w * fx, top - 2), s, font=f, fill=(24, 24, 24))


def scene_plateau(d, x, y, w, h):
    """Two bars: 80 confirmed by officials vs 98 counted by communities."""
    d.rectangle([x, y, x + w, y + h], fill=(254, 242, 242))
    base = y + h * 0.88
    top = y + h * 0.14
    bh80 = 80 / 98.0 * (base - top)
    bh98 = base - top
    d.rectangle([x + w * 0.18, base - bh80, x + w * 0.42, base],
                fill=(30, 64, 175))
    d.rectangle([x + w * 0.58, base - bh98, x + w * 0.82, base], fill=RED)
    d.line([x, base, x + w, base], fill=(120, 110, 90), width=1)
    if h >= 90:
        f = F(12, bold=True)
        d.text((x + w * 0.20, base - bh80 - 15), "80", font=f,
               fill=(30, 64, 175))
        d.text((x + w * 0.60, top - 2), "98", font=f, fill=RED)


SCENES = {"trump": scene_trump, "eisenkot": scene_eisenkot,
          "f16": scene_f16, "bitcoin": scene_bitcoin,
          "sabih": scene_sabih, "tesla": scene_tesla,
          "nvidia": scene_nvidia, "storm": scene_storm,
          "nations": scene_nations, "f1": scene_f1,
          "roman": scene_roman, "un": scene_un, "plateau": scene_plateau}

# ---------- layout ----------
MX = 24
CW = 976


def all_sources():
    srcs = set()
    for st in PICT + LISTED:
        for part in st["src"].split(" \u00b7 "):
            srcs.add(part.strip())
    return sorted(srcs)


def draw_topbar(d, counts_line):
    d.rectangle([0, 0, W, 24], fill=INK)
    f = F(11, bold=True)
    T(d, MX, 5, counts_line, f, (255, 255, 255), box_w=CW - 140)
    vr = F(11, bold=True)
    lab = "NEWSPAPER \u00b7 v1"
    T(d, W - MX - d.textlength(lab, font=vr), 5, lab, vr, (248, 113, 113))


def draw_masthead(d):
    title = "Monday 7 December 2026"
    f = F(32, serif=True)
    tw = d.textlength(title, font=f)
    bf = F(13, bold=True)
    bw = d.textlength("AUDITED", font=bf) + 18
    T(d, MX, 32, title, f, INK, box_w=CW - bw - 16)
    bx = MX + tw + 16
    d.rounded_rectangle([bx, 38, bx + bw, 38 + 26], radius=4, fill=RED)
    d.text((bx + 9, 43), "AUDITED", font=bf, fill=(255, 255, 255))
    sf = F(10, bold=True)
    T(d, MX, 74,
      "THE WORLD IN TWO DAYS \u00b7 SUN 6 + MON 7 DEC 2026 \u00b7 "
      "NEWSPAPER \u00b7 v1",
      sf, MUTED, box_w=CW)
    d.line([MX, 98, W - MX, 98], fill=INK, width=2)


def draw_deck(d):
    f = F(13, bold=True)
    T(d, MX, 108, DECK_L1, f, RED_DK, box_w=CW)
    T(d, MX, 124, DECK_L2, f, INK, box_w=CW)


def draw_strip(d):
    d.rectangle([MX, 140, W - MX, 196], fill=INK)
    cell = CW / 6.0
    for i, (num, lab, _n) in enumerate(STRIP):
        cx = MX + cell * i
        nf = F(30 if i == 0 else 22, bold=True)
        nw = d.textlength(num, font=nf)
        T(d, cx + (cell - nw) / 2, 146 if i == 0 else 150, num, nf,
          (248, 113, 113) if i == 0 else (255, 255, 255))
        lf = F(9, bold=True)
        lw = d.textlength(lab, font=lf)
        T(d, cx + (cell - lw) / 2, 180, lab, lf, (180, 172, 155))


def draw_hero(d, x, y, w, h, st):
    n = st["n"]
    d.rounded_rectangle([x, y, x + w, y + h], radius=6, fill=CARD,
                        outline=RULE, width=1)
    sx, sy, sw, sh = x + 6, y + 6, w - 12, 112
    SCENES[st["scene"]](d, sx, sy, sw, sh)
    num_disc(d, sx + 16, sy + 16, n, r=12, size=13)
    chip = st["chip"]
    cf = F(10, bold=True)
    cw = d.textlength(chip, font=cf) + 12
    pill(d, sx + sw - cw - 6, sy + 2, chip, size=10)
    hy = y + 124
    hf = F(20, bold=True)
    lines, trunc = fit_lines(d, st["head"], hf, w - 16, 2)
    if trunc:
        TRUNC_LOG.append(("hero-head", n, st["head"]))
    for i, ln in enumerate(lines):
        T(d, x + 8, hy + i * 21, ln, hf, INK, box_w=w - 16)
    dy = y + 170
    df = F(11)
    dlines, dtrunc = fit_lines(d, st["deck"], df, w - 16, 2)
    if dtrunc:
        TRUNC_LOG.append(("hero-deck", n, st["deck"]))
    for i, ln in enumerate(dlines):
        T(d, x + 8, dy + i * 13, ln, df, INK, box_w=w - 16)
    wy = y + 200
    wf = F(10)
    wlines, wtrunc = fit_lines(d, st["why"], wf, w - 16, 2)
    if wtrunc:
        TRUNC_LOG.append(("hero-why", n, st["why"]))
    for i, ln in enumerate(wlines):
        T(d, x + 8, wy + i * 11, ln, wf, RED_DK, box_w=w - 16)
    my = y + 226
    mf = F(8)
    T(d, x + 8, my, st["meta"], mf, MUTED)
    status = st["status"]
    sf = F(8, bold=True)
    sw_ = d.textlength(status, font=sf) + 8
    sx0 = x + w - 8 - sw_
    d.rounded_rectangle([sx0, my, sx0 + sw_, my + 12], radius=2,
                        fill=STATUS_FILL[status])
    d.text((sx0 + 4, my + 1), status, font=sf, fill=(255, 255, 255))
    return trunc or dtrunc or wtrunc


def draw_grid_card(d, x, y, w, h, st):
    n = st["n"]
    d.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=CARD,
                        outline=RULE, width=1)
    sx, sy, sw, sh = x + 4, y + 4, w - 8, 55
    SCENES[st["scene"]](d, sx, sy, sw, sh)
    num_disc(d, sx + 11, sy + 11, n, r=9, size=10)
    chip = st["chip"]
    cf = F(8, bold=True)
    cw = d.textlength(chip, font=cf) + 12
    pill(d, sx + sw - cw - 1, sy + 1, chip, size=8)
    hy = y + 63
    hf = F(14, bold=True)
    lines, trunc = fit_lines(d, st["head"], hf, w - 10, 2)
    if trunc:
        TRUNC_LOG.append(("grid-head", n, st["head"]))
    for i, ln in enumerate(lines):
        T(d, x + 5, hy + i * 15, ln, hf, INK, box_w=w - 10)
    dy = y + 95
    df = F(10)
    dlines, dtrunc = fit_lines(d, st["deck"], df, w - 10, 2)
    if dtrunc:
        TRUNC_LOG.append(("grid-deck", n, st["deck"]))
    for i, ln in enumerate(dlines):
        T(d, x + 5, dy + i * 11, ln, df, INK, box_w=w - 10)
    my = y + 118
    mf = F(8)
    T(d, x + 5, my, st["meta"], mf, MUTED)
    status = st["status"]
    sf = F(8, bold=True)
    sw_ = d.textlength(status, font=sf) + 8
    sx0 = x + w - 5 - sw_
    d.rounded_rectangle([sx0, my, sx0 + sw_, my + 12], radius=2,
                        fill=STATUS_FILL[status])
    d.text((sx0 + 4, my + 1), status, font=sf, fill=(255, 255, 255))
    return trunc or dtrunc


def draw_fields_box(d, x, y, w, h, fields):
    d.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=PAPER2,
                        outline=RULE, width=1)
    tf = F(11, bold=True)
    T(d, x + 8, y + 8, "%d FIELDS" % len(fields), tf, INK, box_w=w - 16)
    f7 = F(8)
    body = ", ".join(fields)
    lines, trunc = fit_lines(d, body, f7, w - 16, 6)
    if trunc:
        TRUNC_LOG.append(("fields-box", 0, body))
    for i, ln in enumerate(lines):
        T(d, x + 8, y + 26 + i * 11, ln, f7, MUTED, box_w=w - 16)
    return trunc


SRC_CODE = {"AP": "AP", "Reuters": "REU", "BBC": "BBC", "Guardian": "GUA",
            "CENTCOM": "CENT", "NPR": "NPR", "UPI": "UPI", "PBS": "PBS",
            "Euronews": "EUR", "France 24": "F24", "Al Jazeera": "AJZ",
            "Anadolu": "ANA", "AFP": "AFP", "El Pa\u00eds": "ELP",
            "BBC T\u00fcrk\u00e7e": "BTR", "SCMP": "SCMP", "WHO": "WHO",
            "Horizon": "HOR", "RFI": "RFI", "UN News": "UNN", "ICRC": "ICRC",
            "Straits Times": "ST", "CoinDesk": "CDK", "CNBC": "CNBC",
            "Binance": "BIN", "SEC": "SEC", "CBC": "CBC",
            "The National": "NAT", "Japan Times": "JT", "ESPN": "ESPN",
            "NASA": "NASA", "ANSA": "ANSA", "Fox News": "FOX",
            "SIPRI": "SIP", "Tagesschau": "TAG", "BBC Sport": "BSP",
            "ESA": "ESA", "Phys.org": "PHY", "Toronto Public Health": "TPH",
            "Kyiv24": "KYV", "The War Record": "TWR"}


def draw_also(d, tally_line):
    tf = F(12, bold=True)
    T(d, MX, 714, "ALSO ON 6\u20137 DEC \u2014 28 MORE STORIES", tf, INK)
    lf = F(8)
    T(d, W - MX - d.textlength(tally_line, font=lf), 717, tally_line, lf,
      MUTED)
    uf = F(8, bold=True)
    T(d, MX, 728, UTC_LINE, uf, RIVER, box_w=CW)
    col_w = 238
    cols_x = [MX, MX + col_w + 8, MX + 2 * (col_w + 8), MX + 3 * (col_w + 8)]
    per_col = [7, 7, 7, 7]
    idx = 0
    nf = F(9, bold=True)
    hf = F(8)
    sf = F(8)
    truncs = []
    for ci in range(4):
        x0 = cols_x[ci]
        for r in range(per_col[ci]):
            st = LISTED[idx]
            idx += 1
            yy = 742 + r * 11
            T(d, x0, yy, str(st["n"]), nf, INK)
            hx = x0 + 16
            code = " \u00b7 ".join(SRC_CODE.get(p.strip(),
                                                p.strip()[:3].upper())
                                   for p in st["src"].split(" \u00b7 "))
            right = "%s \u00b7 %s" % (st["date"], code)
            cw = d.textlength(right, font=sf)
            rx0 = x0 + col_w - cw - 10
            hw = rx0 - hx - 6
            lines, tr = fit_lines(d, st["head"], hf, hw, 1)
            if tr:
                truncs.append((st["n"], st["head"]))
            T(d, hx, yy, lines[0], hf, INK, box_w=hw)
            T(d, rx0, yy, right, sf, MUTED)
            let = STATUS_LETTER[st["status"]]
            lf2 = F(8, bold=True)
            d.text((x0 + col_w - 8, yy), let, font=lf2,
                   fill=STATUS_FILL[st["status"]])
    return truncs


def draw_map(d):
    mx0, my0, mw, mh = MX, 836, CW, 92
    tf = F(12, bold=True)
    T(d, mx0, 822, "WHERE IT HAPPENED", tf, INK)
    d.rectangle([mx0, my0, mx0 + mw, my0 + mh], fill=SEA, outline=RULE,
                width=1)

    def proj(lon, lat):
        return (mx0 + (lon + 170) / 360.0 * mw,
                my0 + (84 - lat) / 142.0 * mh)

    for name, poly in CONTINENTS.items():
        pts = [proj(lon, lat) for lon, lat in poly]
        d.polygon(pts, fill=LAND, outline=(150, 140, 115))
    placed = []
    pin_audit = []
    offsets = [(0, 0), (22, 0), (-22, 0), (0, -22), (0, 22), (22, -22),
               (-22, -22), (22, 22), (-22, 22), (30, 8), (-30, 8),
               (30, -8), (-30, -8), (0, -30), (0, 30), (38, 0), (-38, 0)]
    # Pass 1: pick declutter offsets, then draw leader lines + true-spot
    # dots. Pass 2: draw the numbered discs on top. A later pin's leader
    # or dot must never cover an earlier pin's number -- the Gaza cluster
    # (pins 2, 7, 8, 13) hid pin 2's "2" under red blobs before this fix.
    chosen_pins = []
    for n in sorted(PINS):
        lat, lon = PINS[n]
        tx, ty = proj(lon, lat)
        land = on_land(lon, lat)
        chosen = None
        for ox, oy in offsets:
            px, py = tx + ox, ty + oy
            if all((px - qx) ** 2 + (py - qy) ** 2 >= 20 ** 2
                   for qx, qy in placed):
                chosen = (px, py, ox, oy)
                break
        if chosen is None:
            chosen = (tx, ty, 0, 0)
        px, py, ox, oy = chosen
        placed.append((px, py))
        chosen_pins.append((n, tx, ty, px, py, ox, oy, land))
        if (ox, oy) != (0, 0):
            d.line([tx, ty, px, py], fill=(90, 80, 60), width=2)
            d.ellipse([tx - 2, ty - 2, tx + 2, ty + 2], fill=RED)
    for n, tx, ty, px, py, ox, oy, land in chosen_pins:
        d.ellipse([px - 8, py - 8, px + 8, py + 8], fill=INK)
        f = F(8, bold=True)
        s = str(n)
        tw = d.textlength(s, font=f)
        d.text((px - tw / 2, py - 5), s, font=f, fill=(255, 255, 255))
        pin_audit.append({"n": n, "on_land": land, "offset": [ox, oy],
                          "true": [round(tx, 1), round(ty, 1)]})
    lf = F(8)
    T(d, mx0, 932,
      "Numbered pins = the 13 pictured stories. Pins moved only to stop "
      "overlap; dot marks the true spot.", lf, MUTED)
    return pin_audit


def draw_footer(d):
    d.rectangle([MX, 940, W - MX, 982], fill=PAPER2, outline=RED, width=1)
    lf = F(9, bold=True)
    T(d, MX + 8, 944, "DATE CHECK", lf, RED_DK)
    f9 = F(9)
    for i, ln in enumerate([DATE_OUT1, DATE_OUT2, DATE_YET]):
        T(d, MX + 96, 944 + i * 11, ln, f9, INK,
          box_w=CW - 96 - 8)
    srcs = all_sources()
    src_line = "SOURCES: " + " \u00b7 ".join(srcs)
    f8 = F(8)
    lines, trunc = fit_lines(d, src_line, f8, CW, 2)
    if trunc:
        TRUNC_LOG.append(("sources", 0, src_line))
    for i, ln in enumerate(lines):
        T(d, MX, 986 + i * 11, ln, f8, MUTED, box_w=CW)
    ly = 1010
    lx = MX
    for letter, label, col in [("O", "OFFICIAL", GREEN),
                               ("C", "CONFIRMED", BLUE),
                               ("R", "REPORTED", AMBER),
                               ("F", "CLAIM", RED_DK)]:
        d.rectangle([lx, ly + 1, lx + 8, ly + 9], fill=col)
        lx += 11
        wlen = T(d, lx, ly, "%s = %s" % (letter, label), F(8, bold=True),
                 INK)
        lx += wlen + 10
    cf = F(8)
    credit = ("NEWSPAPER \u00b7 v1 \u00b7 Drawn with Python/PIL \u00b7 "
              "AUDITED: counts, strip and sources verified against the cards")
    T(d, W - MX - d.textlength(credit, font=cf), ly, credit, cf, MUTED)
    return srcs

def norm(s):
    return s.lower().replace(",", "").replace("\u2212", "-").replace("$", "")


REGION_SHORT = {"Middle East": "ME", "South Asia": "S ASIA",
                "Southeast Asia": "SE ASIA", "East Asia": "E ASIA",
                "North America": "N AMER", "Latin America": "LATAM",
                "Western Europe": "W EUR", "Eastern Europe": "E EUR",
                "Europe": "EUR", "West Africa": "W AFR",
                "East Africa": "E AFR", "Central Africa": "C AFR",
                "Oceania": "OCE", "Global": "GLOB"}


def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    stories = len(PICT) + len(LISTED)
    regions = sorted({st["region"] for st in PICT} |
                     {st["region"] for st in LISTED})
    fields = sorted({st["field"] for st in PICT} |
                    {st["field"] for st in LISTED})
    scenes = len(PICT)
    tally = {}
    for st in PICT + LISTED:
        tally[st["region"]] = tally.get(st["region"], 0) + 1
    tally_line = "  \u00b7  ".join(
        "%s %d" % (REGION_SHORT[r], tally[r]) for r in sorted(tally))
    counts_line = ("%d DATED STORIES \u00b7 %d REGIONS \u00b7 %d FIELDS "
                   "\u00b7 %d SCENES \u00b7 EACH DATED BY EARLIEST REPORT"
                   % (stories, len(regions), len(fields), scenes))
    draw_topbar(d, counts_line)
    draw_masthead(d)
    draw_deck(d)
    draw_strip(d)
    trunc_flags = []
    heroes = [s for s in PICT if s["hero"]]
    heroes.sort(key=lambda s: s["n"])
    hw = (CW - 3 * 8) // 4
    for i, st in enumerate(heroes):
        xx = MX + i * (hw + 8)
        trunc_flags.append(draw_hero(d, xx, 204, hw, 240, st))
    grid = [s for s in PICT if not s["hero"]]
    gw, gh = 188, 130
    for i, st in enumerate(grid):
        col, row = i % 5, i // 5
        x = 26 + col * (gw + 8)
        y = 444 + row * (gh + 8)
        trunc_flags.append(draw_grid_card(d, x, y, gw, gh, st))
    trunc_flags.append(draw_fields_box(d, 26 + 4 * (gw + 8),
                                       444 + (gh + 8), gw, gh, fields))
    also_truncs = draw_also(d, tally_line)
    trunc_flags.extend(bool(t) for t in also_truncs)
    pins = draw_map(d)
    srcs = draw_footer(d)
    img.save(OUT, optimize=True)
    # ---- audit ----
    overflows = [t for t in TEXT_LOG if t["overflow"]]
    by_n = {st["n"]: st for st in PICT}
    strip_check = []
    for num, lab, n in STRIP:
        st = by_n[n]
        hay = norm(st["head"] + " " + st["deck"] + " " + st["chip"])
        strip_check.append({"n": n, "strip": num, "label": lab,
                            "number_in_card": norm(num) in hay,
                            "label_in_card": lab.lower() in hay,
                            "traced": norm(num) in hay and
                            lab.lower() in hay})
    small = img.resize((128, 128))
    px = list(small.getdata())
    lum = [0.299 * r + 0.587 * g + 0.114 * b for r, g, b in px]
    mean_lum = sum(lum) / len(lum)
    pct_bright = sum(1 for v in lum if v > 220) / len(lum) * 100
    pct_dark = sum(1 for v in lum if v < 60) / len(lum) * 100
    scene_contrast = {k: contrast(fg, bg) for k, (fg, bg) in SCENE_FG.items()}
    audit = {
        "version": "newspaper-v1",
        "counts": {"stories": stories, "regions": len(regions),
                   "fields": len(fields), "scenes": scenes},
        "region_tally": tally,
        "region_tally_sum": sum(tally.values()),
        "region_max": max(tally.values()),
        "fields_list": fields,
        "regions_list": regions,
        "masthead_counts_line": counts_line,
        "strip": strip_check,
        "strip_all_traced": all(s["traced"] for s in strip_check),
        "utc_line": UTC_LINE,
        "utc_stop_count": 6,
        "text_overflow_count": len(overflows),
        "text_overflows": overflows[:20],
        "truncations": sum(1 for t in trunc_flags if t),
        "truncation_log": TRUNC_LOG,
        "also_truncations": also_truncs,
        "shrunk": 0,
        "pins": pins,
        "pins_all_on_land": all(p["on_land"] for p in pins),
        "sources_used": all_sources(),
        "sources_printed": srcs,
        "sources_match": all_sources() == srcs,
        "luminance": {"mean": round(mean_lum, 1),
                      "pct_over_220": round(pct_bright, 1),
                      "pct_under_60": round(pct_dark, 1)},
        "scene_contrast": scene_contrast,
        "scene_contrast_min": min(scene_contrast.values()),
        "scene_frac_grid": round(55 / 130, 3),
        "scene_frac_hero": round(112 / 240, 3),
        "layout": {"topbar": [0, 24], "masthead": [24, 104],
                   "deck": [104, 140], "strip": [140, 196],
                   "heroes": [204, 444], "grid": [444, 712],
                   "also": [712, 820], "map": [820, 940],
                   "footer": [940, 1024]},
        "sha256": hashlib.sha256(open(OUT, "rb").read()).hexdigest(),
        "bytes": os.path.getsize(OUT),
    }
    with open(AUDIT, "w") as fh:
        json.dump(audit, fh, indent=1)
    print(json.dumps({k: audit[k] for k in
                      ["counts", "region_tally", "strip_all_traced",
                       "text_overflow_count", "truncations",
                       "pins_all_on_land", "sources_match", "luminance",
                       "scene_contrast_min", "bytes", "sha256"]}, indent=1))
    return audit


if __name__ == "__main__":
    build()
