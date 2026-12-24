"""Builds the images on the Onrig organisation profile.

Text is outlined from Geist, so it renders the same without the font installed.

    python3 make.py FONT_DIR path/to/stats.json

FONT_DIR holds the Geist TTF files (npm package "geist", dist/fonts/geist-sans).
stats.json is the benchmark file the brand cards are built from. Needs fontTools.
"""
import json
import os
import sys

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

FONT_DIR, STATS = sys.argv[1], sys.argv[2]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
THEMES = {
    "dark": dict(fg="#EDEDED", muted="#9A9A9A", faint="#7D7D7D", bg="#0A0A0A",
                 line="#2A2A2A", track="#171717", bar="#3A3A3A", glow="0.22"),
    "light": dict(fg="#0A0A0A", muted="#55555C", faint="#6E6E76", bg="#FFFFFF",
                  line="#DCDCE1", track="#F0F0F2", bar="#C9C9CF", glow="0.14"),
}
STOPS = ('<stop offset="0" stop-color="#3D7BFF"/><stop offset="0.5" stop-color="#8B5CFF"/>'
         '<stop offset="1" stop-color="#FF4FA8"/>')
fonts = {}


def text(s, size, x, y, fill, weight="Regular", track=0.0, anchor="start"):
    if weight not in fonts:
        f = TTFont(os.path.join(FONT_DIR, f"Geist-{weight}.ttf"))
        fonts[weight] = (f.getGlyphSet(), f["head"].unitsPerEm, f.getBestCmap())
    glyphs, upm, cmap = fonts[weight]
    sc = size / upm
    names = [cmap[ord(c)] for c in s]
    width = sum(glyphs[n].width * sc + track * size for n in names) - track * size
    cx = x - {"start": 0, "middle": width / 2, "end": width}[anchor]
    paths = []
    for n in names:
        pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        glyphs[n].draw(TransformPen(pen, (sc, 0, 0, -sc, cx, y)))
        paths.append(pen.getCommands())
        cx += glyphs[n].width * sc + track * size
    return f'<path fill="{fill}" d="{"".join(paths)}"/>'


def rig(fg, x, y, scale):
    return (f'<g transform="translate({x} {y}) scale({scale})">'
            f'<g stroke="{fg}" stroke-width="9" stroke-linecap="round">'
            '<path d="M50 14 22 88M50 14 78 88M33 58H67M33 58 78 88M67 58 22 88"/></g>'
            f'<g fill="{fg}"><circle cx="22" cy="88" r="10"/><circle cx="78" cy="88" r="10"/>'
            '<circle cx="33" cy="58" r="9"/><circle cx="67" cy="58" r="9"/></g>'
            '<circle cx="50" cy="14" r="13" fill="url(#light)"/></g>')


def save(name, w, h, body, title, defs=""):
    with open(os.path.join(OUT, name), "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
                f'role="img" aria-label="{title}"><title>{title}</title><defs>'
                f'<linearGradient id="light" x1="0" y1="0" x2="1" y2="1">{STOPS}</linearGradient>'
                f'{defs}</defs>{body}</svg>\n')


def panel(w, h, t):
    """A rounded card with a soft glow and a thin gradient line on its top edge."""
    defs = ('<linearGradient id="edge" x1="0" y1="0" x2="1" y2="0">'
            '<stop offset="0" stop-color="#3D7BFF" stop-opacity="0"/>'
            '<stop offset="0.25" stop-color="#3D7BFF"/><stop offset="0.5" stop-color="#8B5CFF"/>'
            '<stop offset="0.75" stop-color="#FF4FA8"/>'
            '<stop offset="1" stop-color="#FF4FA8" stop-opacity="0"/></linearGradient>'
            f'<radialGradient id="glow" gradientUnits="userSpaceOnUse" cx="{w / 2}" cy="0" r="{w * .6}">'
            f'<stop offset="0" stop-color="#8B5CFF" stop-opacity="{t["glow"]}"/>'
            '<stop offset="1" stop-color="#8B5CFF" stop-opacity="0"/></radialGradient>')
    box = f'x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14"'
    body = (f'<rect {box} fill="{t["bg"]}"/><rect {box} fill="url(#glow)" stroke="{t["line"]}"/>'
            f'<rect x="24" y="0" width="{w - 48}" height="1.5" fill="url(#edge)"/>')
    return body, defs


ICONS = {
    # one address fanning out to several models
    "gateway": '<path d="M4 14H11M11 14C16 14 16 5 22 5M11 14H22M11 14C16 14 16 23 22 23"/>'
               '<circle cx="4" cy="14" r="2.5"/><circle cx="23" cy="5" r="2.5"/>'
               '<circle cx="23" cy="14" r="2.5"/><circle cx="23" cy="23" r="2.5"/>',
    # a chip
    "inference": '<rect x="6" y="6" width="16" height="16" rx="3"/><rect x="11" y="11" width="6" height="6" rx="1"/>'
                 '<path d="M10 2V6M18 2V6M10 22V26M18 22V26M2 10H6M2 18H6M22 10H26M22 18H26"/>',
    # a terminal prompt
    "cli": '<rect x="2" y="4" width="24" height="20" rx="4"/><path d="M7 10 11 14 7 18M13 19H20"/>',
}
CARDS = [
    ("gateway", "Gateway", ["One OpenAI-compatible", "address for every model."], "Onrig/gateway"),
    ("inference", "Inference", ["Hand-tuned kernels for", "the GPU you already own."], "Onrig/inference"),
    ("cli", "onrig CLI", ["Run the gateway and talk", "to it from the terminal."], "Onrig/onrig"),
]

with open(STATS) as f:
    cascade = next(m for m in json.load(f)["models"] if m["id"] == "cascade-3")
stats = dict(cascade["stats"])
bars = {label: value for label, value, _ in cascade["bars"]}
ours, theirs = bars["one chat, Onrig"], bars["one chat, llama.cpp"]

for theme, t in THEMES.items():
    # hero: mark, plain word, tagline
    w, h = 830, 250
    glow = ('<radialGradient id="hero" gradientUnits="userSpaceOnUse" cx="415" cy="96" r="150" '
            'gradientTransform="translate(415 96) scale(2.7 0.62) translate(-415 -96)">'
            f'<stop offset="0" stop-color="#8B5CFF" stop-opacity="{t["glow"]}"/>'
            '<stop offset="1" stop-color="#8B5CFF" stop-opacity="0"/></radialGradient>')
    body = (f'<rect width="{w}" height="{h}" fill="url(#hero)"/>' + rig(t["fg"], 275, 46, .92)
            + text("onrig", 84, 381, 127, t["fg"], "SemiBold", -.05)
            + text("Every model, on your own rig.", 36, 415, 205, t["fg"], "SemiBold", -.035, "middle"))
    save(f"hero-{theme}.svg", w, h, body, "Onrig. Every model, on your own rig.", glow)

    for key, title, lines, repo in CARDS:
        w, h = 270, 196
        body, defs = panel(w, h, t)
        body += (f'<g transform="translate(22 26)" fill="none" stroke="{t["fg"]}" stroke-width="1.7" '
                 f'stroke-linecap="round" stroke-linejoin="round">{ICONS[key]}</g>')
        body += text(title, 22, 22, 94, t["fg"], "SemiBold", -.03)
        for i, line in enumerate(lines):
            body += text(line, 15, 22, 122 + 21 * i, t["muted"])
        body += text(repo, 12.5, 22, 174, t["faint"])
        body += text("\u2192", 16, 248, 175, t["fg"], "Medium", 0, "end")
        save(f"card-{key}-{theme}.svg", w, h, body, f"{title}: {' '.join(lines)}", defs)

    for key, value, unit, label in (
            ("one-chat", stats["one chat"], "tok/s", "one chat"),
            ("four-chats", stats["four chats"], "tok/s", "four chats at once"),
            ("context", stats["context"], "tokens", "of context")):
        w, h = 270, 132
        body, defs = panel(w, h, t)
        number = text(value, 46, 22, 64, "url(#light)" if key == "one-chat" else t["fg"], "SemiBold", -.045)
        body += number + text(unit, 14, 248, 64, t["muted"], anchor="end")
        body += text(label, 14, 22, 89, t["fg"], "Medium")
        if key == "one-chat":
            body += text(f"llama.cpp, same card: {theirs} tok/s", 12.5, 22, 111, t["faint"])
        elif key == "four-chats":
            body += text("total, measured at the engine", 12.5, 22, 111, t["faint"])
        else:
            body += text("one chat, on a 24 GB card", 12.5, 22, 111, t["faint"])
        save(f"stat-{key}-{theme}.svg", w, h, body, f"{value} {unit} {label}", defs)

assert str(ours) == stats["one chat"]
