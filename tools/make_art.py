#!/usr/bin/env python3
"""Generates the bundled SVG artwork (logo, favicon, hero, members, items, news covers).

Run:  python tools/make_art.py      (re-creates public/assets/art/*)
All artwork is original, procedural and fictional.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scrap import seed  # noqa: E402

OUT = ROOT / "public" / "assets" / "art"
RED = "#e10a22"
RARITY = {"common": "#8b8d98", "uncommon": "#d0d3dc", "rare": "#ff8a1f", "epic": "#ff2b3f", "legendary": "#ffd24a"}

DEFS = """
<defs>
  <radialGradient id="bg" cx="50%" cy="58%" r="75%">
    <stop offset="0" stop-color="{c}" stop-opacity=".38"/><stop offset=".55" stop-color="#14141a"/>
    <stop offset="1" stop-color="#06060a"/>
  </radialGradient>
  <linearGradient id="metal" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#7a7d8c"/><stop offset=".45" stop-color="#3b3d48"/><stop offset="1" stop-color="#1a1b22"/>
  </linearGradient>
  <linearGradient id="dark" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#2a2b34"/><stop offset="1" stop-color="#101116"/>
  </linearGradient>
  <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
    <feGaussianBlur stdDeviation="7" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
    <path d="M40 0H0V40" fill="none" stroke="#fff" stroke-opacity=".05"/>
  </pattern>
  <pattern id="hazard" width="24" height="24" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <rect width="12" height="24" fill="{c}" fill-opacity=".16"/>
  </pattern>
</defs>"""


def frame(w, h, body, c=RED, hazard=True):
    d = DEFS.replace("{c}", c)
    br = f'stroke="{c}" stroke-width="3" fill="none" opacity=".9"'
    haz = f'<rect x="0" y="{h - 26}" width="{w}" height="26" fill="url(#hazard)"/>' if hazard else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid slice">'
            f'{d}<rect width="{w}" height="{h}" fill="url(#bg)"/><rect width="{w}" height="{h}" fill="url(#grid)"/>'
            f'{haz}<path d="M18 52V18H52M{w - 18} 52V18H{w - 52}M18 {h - 52}V{h - 18}H52M{w - 18} {h - 52}V{h - 18}H{w - 52}" {br}/>'
            f'{body}</svg>')


# ------------------------------------------------------------ item shapes
# Each returns SVG in a local 400x300 box. m = metal style, a = accent colour.
def S(c):  # shared style strings
    return (f'fill="url(#metal)" stroke="{c}" stroke-width="2.5" stroke-linejoin="round"',
            f'fill="url(#dark)" stroke="#000" stroke-opacity=".5" stroke-width="1.5" stroke-linejoin="round"',
            f'fill="{c}" filter="url(#glow)"')


def pistol(c):
    m, d, a = S(c)
    return (f'<polygon points="50,108 318,108 330,122 330,152 210,152 200,168 188,170 176,236 122,236 136,152 50,152" {m}/>'
            f'<path d="M168 152v22q0 22 22 22h22v-10h-15q-9 0-9-12v-22" fill="none" stroke="{c}" stroke-width="3"/>'
            f'<rect x="330" y="124" width="28" height="20" {d}/><rect x="62" y="118" width="190" height="7" {a}/>'
            + "".join(f'<line x1="{x}" y1="112" x2="{x}" y2="148" stroke="#000" stroke-opacity=".45" stroke-width="3"/>' for x in range(66, 112, 9)))


def rifle(c, rail=False):
    m, d, a = S(c)
    s = (f'<polygon points="12,132 60,118 150,118 150,110 330,110 330,122 388,122 388,134 330,134 330,142 250,142 238,152 206,152 '
         f'200,210 168,210 176,152 150,152 130,170 96,202 72,196 84,150 60,150 12,164" {m}/>'
         f'<rect x="168" y="86" width="96" height="16" rx="5" {d}/><rect x="180" y="100" width="8" height="12" {d}/>'
         f'<rect x="244" y="100" width="8" height="12" {d}/><circle cx="170" cy="94" r="9" {d}/><circle cx="262" cy="94" r="7" {d}/>'
         f'<rect x="160" y="124" width="150" height="6" {a}/>')
    if rail:
        s += "".join(f'<rect x="{150 + i * 30}" y="98" width="12" height="52" rx="3" {a}/>' for i in range(5))
        s += f'<rect x="330" y="116" width="70" height="4" {a}/><rect x="330" y="136" width="70" height="4" {a}/>'
    return s


def shotgun(c):
    m, d, a = S(c)
    return (f'<polygon points="26,124 120,118 340,108 376,114 376,152 340,158 150,160 130,172 96,220 58,216 76,164 26,164" {m}/>'
            f'<rect x="146" y="162" width="196" height="18" rx="9" {d}/><rect x="340" y="116" width="46" height="30" rx="4" {d}/>'
            + "".join(f'<rect x="{180 + i * 28}" y="124" width="14" height="22" {a}/>' for i in range(5))
            + f'<circle cx="381" cy="131" r="9" {a}/>')


def cleaver(c):
    m, d, a = S(c)
    return ('<g transform="rotate(-28 200 150)">'
            f'<rect x="30" y="134" width="130" height="30" rx="8" {d}/>'
            + "".join(f'<line x1="{x}" y1="136" x2="{x}" y2="162" stroke="{c}" stroke-opacity=".6" stroke-width="2"/>' for x in range(46, 150, 14))
            + f'<rect x="156" y="124" width="14" height="50" rx="3" {m}/>'
            f'<polygon points="170,116 336,104 360,132 350,196 170,178" {m}/>'
            f'<circle cx="214" cy="146" r="9" {d}/><circle cx="252" cy="148" r="9" {d}/><circle cx="290" cy="150" r="9" {d}/>'
            f'<polyline points="346,110 362,134 352,198" fill="none" stroke="{c}" stroke-width="5" filter="url(#glow)"/></g>')


def blade(c):
    m, d, a = S(c)
    return ('<g transform="rotate(-12 200 150)">'
            f'<rect x="22" y="142" width="96" height="20" rx="8" {d}/><polygon points="116,122 134,122 134,182 116,182" {m}/>'
            f'<path d="M134 134 L368 112 Q396 148 366 176 L134 170 Z" {m}/>'
            f'<path d="M140 152 L360 144" stroke="{c}" stroke-width="5" filter="url(#glow)"/>'
            f'<polygon points="134,134 118,118 118,122 134,134" {a}/><circle cx="26" cy="152" r="10" {a}/></g>')


def hammer(c):
    m, d, a = S(c)
    return ('<g transform="rotate(-24 200 150)">'
            f'<rect x="40" y="140" width="250" height="20" rx="8" {d}/>'
            + "".join(f'<line x1="{x}" y1="142" x2="{x}" y2="158" stroke="{c}" stroke-opacity=".5" stroke-width="2"/>' for x in range(60, 160, 14))
            + f'<rect x="250" y="84" width="110" height="132" rx="10" {m}/>'
            f'<rect x="262" y="98" width="86" height="14" {a}/><rect x="262" y="188" width="86" height="14" {a}/>'
            f'<polygon points="360,116 392,150 360,184" {m}/><circle cx="305" cy="150" r="18" {d}/></g>')


def vest(c, jacket=False):
    m, d, a = S(c)
    s = ''
    if jacket:
        s += (f'<polygon points="92,70 56,236 94,246 122,130" {m}/><polygon points="308,70 344,236 306,246 278,130" {m}/>')
    s += (f'<polygon points="118,36 168,36 200,70 232,36 282,36 316,110 300,258 100,258 84,110" {m}/>'
          f'<polygon points="168,36 200,70 232,36 200,40" fill="#000" fill-opacity=".6"/>'
          f'<rect x="126" y="120" width="60" height="50" {d}/><rect x="214" y="120" width="60" height="50" {d}/>'
          f'<rect x="124" y="190" width="152" height="12" {d}/><line x1="200" y1="70" x2="200" y2="258" stroke="{c}" stroke-width="3" filter="url(#glow)"/>')
    if jacket:
        s += f'<polyline points="92,100 70,230" stroke="{c}" stroke-width="4" fill="none" filter="url(#glow)"/><polyline points="308,100 330,230" stroke="{c}" stroke-width="4" fill="none" filter="url(#glow)"/>'
    else:
        s += f'<rect x="136" y="132" width="40" height="6" {a}/><rect x="224" y="132" width="40" height="6" {a}/>'
    return s


def shield(c):
    m, d, a = S(c)
    return (f'<path d="M200 22 L346 66 V150 Q346 232 200 284 Q54 232 54 150 V66 Z" {m}/>'
            f'<path d="M200 46 L322 82 V150 Q322 212 200 258 Q78 212 78 150 V82 Z" {d}/>'
            f'<polyline points="238,100 160,100 150,128 232,160 222,196 150,196" fill="none" stroke="{c}" stroke-width="12" stroke-linejoin="miter" filter="url(#glow)"/>')


def helmet(c):
    m, d, a = S(c)
    return (f'<path d="M84 210 Q84 64 200 54 Q316 64 316 210 V252 H262 L250 214 H150 L138 252 H84 Z" {m}/>'
            f'<rect x="188" y="40" width="24" height="70" {d}/><rect x="192" y="46" width="16" height="56" {a}/>'
            f'<polygon points="116,134 284,134 272,186 128,186" fill="#07070a" stroke="{c}" stroke-width="2"/>'
            f'<polygon points="124,142 276,142 268,166 132,166" {a} opacity=".85"/>'
            f'<line x1="150" y1="200" x2="150" y2="232" stroke="#000" stroke-opacity=".5" stroke-width="4"/>'
            f'<line x1="250" y1="200" x2="250" y2="232" stroke="#000" stroke-opacity=".5" stroke-width="4"/>')


def drone(c):
    m, d, a = S(c)
    s = ''
    for x, y in ((62, 66), (338, 66), (62, 234), (338, 234)):
        s += f'<line x1="200" y1="150" x2="{x}" y2="{y}" stroke="#3a3c47" stroke-width="12" stroke-linecap="round"/>'
        s += f'<ellipse cx="{x}" cy="{y}" rx="50" ry="12" fill="#000" fill-opacity=".35" stroke="{c}" stroke-width="2.5"/>'
        s += f'<circle cx="{x}" cy="{y}" r="6" {d}/>'
    s += (f'<polygon points="166,116 234,116 262,150 234,184 166,184 138,150" {m}/>'
          f'<circle cx="200" cy="150" r="22" fill="#07070a" stroke="{c}" stroke-width="2.5"/><circle cx="200" cy="150" r="10" {a}/>')
    return s


def chip(c, core=False):
    m, d, a = S(c)
    if core:
        s = f'<circle cx="200" cy="150" r="104" {m}/><circle cx="200" cy="150" r="78" {d}/>'
        s += "".join(f'<line x1="200" y1="150" x2="{200 + 104 * __import__("math").cos(i * 0.7854):.1f}" y2="{150 + 104 * __import__("math").sin(i * 0.7854):.1f}" stroke="{c}" stroke-width="3" opacity=".7"/>' for i in range(8))
        s += f'<circle cx="200" cy="150" r="42" {a}/><circle cx="200" cy="150" r="18" fill="#fff" fill-opacity=".85"/>'
        return s
    s = ''
    for i in range(6):
        p = 118 + i * 33
        s += f'<rect x="{p}" y="38" width="10" height="26" fill="{c}" opacity=".8"/><rect x="{p}" y="236" width="10" height="26" fill="{c}" opacity=".8"/>'
        s += f'<rect x="92" y="{p - 56}" width="26" height="10" fill="{c}" opacity=".8"/><rect x="282" y="{p - 56}" width="26" height="10" fill="{c}" opacity=".8"/>'
    s += (f'<rect x="108" y="58" width="184" height="184" rx="14" {m}/><rect x="146" y="96" width="108" height="108" rx="8" {d}/>'
          f'<path d="M164 150h30l12-24 14 48 12-24h18" fill="none" stroke="{c}" stroke-width="5" stroke-linejoin="round" filter="url(#glow)"/>')
    return s


def car(c, bike=False):
    m, d, a = S(c)
    if bike:
        return (f'<circle cx="86" cy="206" r="54" fill="none" stroke="#2a2b34" stroke-width="16"/><circle cx="86" cy="206" r="54" fill="none" stroke="{c}" stroke-width="2.5"/>'
                f'<circle cx="316" cy="206" r="54" fill="none" stroke="#2a2b34" stroke-width="16"/><circle cx="316" cy="206" r="54" fill="none" stroke="{c}" stroke-width="2.5"/>'
                f'<polygon points="86,206 150,126 250,126 316,206 292,206 240,152 168,152 110,206" {m}/>'
                f'<polygon points="150,126 246,112 276,136 250,148 160,148" {d}/><rect x="168" y="150" width="86" height="40" rx="6" {m}/>'
                f'<polygon points="292,120 326,96 340,106 308,134" {m}/><line x1="316" y1="206" x2="296" y2="128" stroke="{c}" stroke-width="6"/>'
                f'<rect x="188" y="158" width="46" height="8" {a}/><circle cx="86" cy="206" r="10" {a}/><circle cx="316" cy="206" r="10" {a}/>')
    return (f'<polygon points="40,176 96,176 126,118 238,108 274,140 360,150 372,196 40,196" {m}/>'
            f'<polygon points="136,124 232,116 258,142 136,142" fill="#07070a" stroke="{c}" stroke-width="2"/>'
            f'<polyline points="126,118 120,176 M238,108 244,176" fill="none" stroke="{c}" stroke-width="4"/>'
            f'<path d="M126 118 L238 108" stroke="{c}" stroke-width="5" fill="none"/>'
            f'<circle cx="104" cy="206" r="42" fill="#0b0b10" stroke="{c}" stroke-width="3"/><circle cx="104" cy="206" r="16" {a}/>'
            f'<circle cx="306" cy="206" r="42" fill="#0b0b10" stroke="{c}" stroke-width="3"/><circle cx="306" cy="206" r="16" {a}/>'
            f'<rect x="352" y="160" width="20" height="10" {a}/><rect x="40" y="168" width="40" height="6" {a}/>')


def mask(c):
    m, d, a = S(c)
    return (f'<path d="M92 64 Q200 22 308 64 V172 Q308 252 200 288 Q92 252 92 172 Z" fill="#e9e9ee" stroke="{c}" stroke-width="3"/>'
            f'<path d="M92 64 Q200 22 308 64 V172 Q308 252 200 288 Q92 252 92 172 Z" fill="url(#dark)" opacity=".35"/>'
            f'<polygon points="122,116 186,134 178,164 120,152" fill="#07070a"/><polygon points="278,116 214,134 222,164 280,152" fill="#07070a"/>'
            f'<polygon points="130,124 176,138 172,154 128,146" {a}/><polygon points="270,124 224,138 228,154 272,146" {a}/>'
            f'<polygon points="200,162 184,206 216,206" fill="#07070a"/>'
            f'<rect x="146" y="232" width="108" height="26" fill="#07070a"/>'
            + "".join(f'<line x1="{x}" y1="232" x2="{x}" y2="258" stroke="#e9e9ee" stroke-width="4"/>' for x in range(164, 244, 20))
            + f'<polyline points="236,40 222,86 238,110 226,140" fill="none" stroke="{c}" stroke-width="4" filter="url(#glow)"/>')


KINDS = {
    "pistol": pistol, "rifle": rifle, "railgun": lambda c: rifle(c, rail=True), "shotgun": shotgun,
    "cleaver": cleaver, "blade": blade, "hammer": hammer, "vest": vest, "jacket": lambda c: vest(c, True),
    "shield": shield, "helmet": helmet, "drone": drone, "chip": chip, "core": lambda c: chip(c, True),
    "car": car, "bike": lambda c: car(c, True), "mask": mask,
}


def item_svg(kind, rarity):
    c = RARITY[rarity]
    glow = RED if rarity in ("common", "uncommon") else c
    body = f'<g transform="translate(120 96) scale(1.4)">{KINDS[kind](c)}</g>'
    body += f'<rect x="60" y="60" width="150" height="6" fill="{c}" opacity=".9"/>'
    return frame(800, 600, body, glow)


# ------------------------------------------------------------ members
def member_svg(slug, idx):
    c = RED
    face = {
        "vanta": f'<polygon points="238,176 262,150 280,176 300,150 322,176 322,196 238,196" fill="{c}" opacity=".9" filter="url(#glow)"/>',
        "rust": f'<rect x="248" y="300" width="104" height="60" fill="#e9e9ee"/>' + "".join(f'<line x1="{x}" y1="300" x2="{x}" y2="360" stroke="#07070a" stroke-width="5"/>' for x in range(266, 352, 18)),
        "glitch": f'<rect x="228" y="236" width="144" height="40" fill="#07070a" stroke="{c}" stroke-width="2"/>' + "".join(f'<rect x="{236 + i * 22}" y="{244 + (i % 3) * 6}" width="14" height="6" fill="{c}"/>' for i in range(6)) + f'<rect x="210" y="262" width="60" height="6" fill="#fff" opacity=".5"/>',
        "nova": f'<circle cx="352" cy="256" r="26" fill="none" stroke="{c}" stroke-width="3"/><line x1="320" y1="256" x2="384" y2="256" stroke="{c}" stroke-width="2"/><line x1="352" y1="224" x2="352" y2="288" stroke="{c}" stroke-width="2"/>',
        "duster": f'<circle cx="262" cy="256" r="22" fill="#14141a" stroke="{c}" stroke-width="4"/><circle cx="338" cy="256" r="22" fill="#14141a" stroke="{c}" stroke-width="4"/><line x1="284" y1="256" x2="316" y2="256" stroke="{c}" stroke-width="4"/>',
        "cinder": f'<ellipse cx="300" cy="320" rx="44" ry="36" fill="#2a2b34" stroke="{c}" stroke-width="3"/><circle cx="300" cy="320" r="14" fill="#07070a"/><rect x="236" y="330" width="22" height="50" rx="6" fill="#3a3c47" stroke="{c}" stroke-width="2"/>',
    }[slug]
    body = (
        f'<ellipse cx="300" cy="640" rx="260" ry="190" fill="url(#dark)" stroke="{c}" stroke-opacity=".5" stroke-width="2"/>'
        f'<path d="M110 720 Q120 520 300 500 Q480 520 490 720 Z" fill="url(#metal)" stroke="{c}" stroke-opacity=".6" stroke-width="2"/>'
        f'<path d="M170 320 Q170 120 300 100 Q430 120 430 320 Q430 420 300 470 Q170 420 170 320 Z" fill="#0b0b10" stroke="{c}" stroke-width="3"/>'
        f'<path d="M196 330 Q196 210 300 196 Q404 210 404 330 Q404 400 300 430 Q196 400 196 330 Z" fill="#050508"/>'
        f'<polygon points="236,262 284,276 278,296 232,286" fill="{c}" filter="url(#glow)"/>'
        f'<polygon points="364,262 316,276 322,296 368,286" fill="{c}" filter="url(#glow)"/>'
        f'{face}'
        f'<rect x="60" y="640" width="90" height="6" fill="{c}"/><rect x="450" y="640" width="90" height="6" fill="{c}"/>'
    )
    return frame(600, 720, body, c)


# ------------------------------------------------------------ news covers
def news_svg(idx):
    c = RED
    glyph = {
        1: f'<path d="M600 150 C560 230 500 260 520 340 C530 380 560 400 600 400 C660 400 690 350 670 300 C650 330 630 330 630 300 C630 250 660 210 600 150 Z" fill="{c}" filter="url(#glow)"/><path d="M600 260 C580 300 560 320 580 354 C590 372 610 376 620 360 C634 340 616 300 600 260 Z" fill="#ffd24a"/>',
        2: f'<circle cx="600" cy="270" r="120" fill="none" stroke="{c}" stroke-width="6" filter="url(#glow)"/><circle cx="600" cy="270" r="60" fill="none" stroke="{c}" stroke-width="3"/><line x1="440" y1="270" x2="760" y2="270" stroke="{c}" stroke-width="3"/><line x1="600" y1="110" x2="600" y2="430" stroke="{c}" stroke-width="3"/><circle cx="600" cy="270" r="8" fill="{c}"/>',
        3: f'<g transform="translate(470 110) scale(1.3)">{mask(c)}</g>',
        4: f'<path d="M520 140 H680 V230 Q680 330 600 350 Q520 330 520 230 Z" fill="url(#metal)" stroke="{c}" stroke-width="5" filter="url(#glow)"/><path d="M520 170 H470 Q470 250 530 262 M680 170 H730 Q730 250 670 262" fill="none" stroke="{c}" stroke-width="8"/><rect x="580" y="350" width="40" height="50" fill="url(#metal)"/><rect x="540" y="400" width="120" height="26" fill="url(#metal)" stroke="{c}" stroke-width="3"/>',
        5: f'<g transform="translate(450 90) scale(1.5)">{shield(c)}</g>',
    }[idx]
    slashes = "".join(f'<polygon points="{x},0 {x + 70},0 {x - 120},630 {x - 190},630" fill="{c}" opacity="{o}"/>' for x, o in ((160, .07), (300, .12), (900, .06), (1060, .1)))
    return frame(1200, 630, slashes + glyph, c)


# ----------------------------------------------------------------- brand
def logo_mark(c=RED, bg="#0d0d12"):
    return (f'<polygon points="32,3 57,17.5 57,46.5 32,61 7,46.5 7,17.5" fill="{bg}" stroke="{c}" stroke-width="3" stroke-linejoin="round"/>'
            f'<polyline points="44,21 24,21 20,27 20,30 44,35 44,38 40,43 20,43" fill="none" stroke="#f1f1f5" stroke-width="5.5" stroke-linejoin="miter"/>'
            f'<line x1="12" y1="50" x2="52" y2="14" stroke="{c}" stroke-width="3" stroke-linecap="square"/>')


def logo_svg():
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">{logo_mark()}</svg>'


def og_svg():
    c = RED
    d = DEFS.replace("{c}", c)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630">{d}'
            f'<rect width="1200" height="630" fill="url(#bg)"/><rect width="1200" height="630" fill="url(#grid)"/>'
            + "".join(f'<polygon points="{x},0 {x + 80},0 {x - 140},630 {x - 220},630" fill="{c}" opacity="{o}"/>' for x, o in ((220, .08), (420, .14), (960, .08)))
            + f'<g transform="translate(120 175) scale(4.4)">{logo_mark()}</g>'
            f'<text x="440" y="330" font-family="DejaVu Sans, Arial, sans-serif" font-weight="800" font-size="150" fill="#f1f1f5" letter-spacing="10">SCRAP</text>'
            f'<rect x="444" y="358" width="300" height="6" fill="{c}"/>'
            f'<text x="446" y="420" font-family="DejaVu Sans, Arial, sans-serif" font-weight="600" font-size="34" fill="#9a9aa8" letter-spacing="6">GAMING GANG</text>'
            f'</svg>')


def hero_svg():
    c = RED
    d = DEFS.replace("{c}", c)
    towers = "".join(
        f'<polygon points="{x},1080 {x},{y} {x + w * 0.4},{y - 30} {x + w},{y} {x + w},1080" fill="#0a0a0f" stroke="#000" stroke-width="2"/>'
        for x, y, w in ((80, 620, 150), (260, 520, 110), (400, 680, 190), (640, 560, 130), (820, 450, 100), (980, 640, 200),
                        (1230, 540, 120), (1400, 700, 180), (1620, 500, 140), (1780, 620, 160)))
    windows = "".join(f'<rect x="{x}" y="{y}" width="10" height="5" fill="{c}" opacity=".55"/>' for x, y in
                      ((110, 700), (150, 760), (290, 600), (330, 680), (440, 760), (500, 820), (680, 640), (690, 720), (850, 540),
                       (1040, 720), (1100, 800), (1260, 620), (1450, 780), (1650, 580), (1680, 660), (1820, 700)))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" preserveAspectRatio="xMidYMid slice">{d}'
            f'<rect width="1920" height="1080" fill="#07070a"/>'
            f'<radialGradient id="h1" cx="50%" cy="70%" r="60%"><stop offset="0" stop-color="{c}" stop-opacity=".5"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>'
            f'<rect width="1920" height="1080" fill="url(#h1)"/>'
            f'<polygon points="900,0 1000,0 1500,1080 1100,1080" fill="{c}" opacity=".06"/>'
            f'<polygon points="400,0 440,0 700,1080 560,1080" fill="#fff" opacity=".03"/>'
            f'{towers}{windows}<rect width="1920" height="1080" fill="url(#grid)"/></svg>')


def raster(svg_path: Path, png_path: Path, w):
    try:
        subprocess.run(["rsvg-convert", "-w", str(w), "-o", str(png_path), str(svg_path)], check=True)
        return True
    except (OSError, subprocess.CalledProcessError):
        return False


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    write = lambda name, text: (OUT / name).write_text(text, encoding="utf-8")
    write("logo.svg", logo_svg())
    write("favicon.svg", logo_svg())
    write("hero-bg.svg", hero_svg())
    write("og-default.svg", og_svg())
    for slug, *_ in seed.MEMBERS:
        write(f"member-{slug}.svg", member_svg(slug, 0))
    # shop item images are PNG cut-outs (public/assets/art/item-<slug>.png), not generated
    for i in range(1, 6):
        write(f"news-{i}.svg", news_svg(i))
    ok = raster(OUT / "og-default.svg", OUT / "og-default.png", 1200)
    print("art written to", OUT, "| og png:", "ok" if ok else "SKIPPED (rsvg-convert missing)")


if __name__ == "__main__":
    main()
