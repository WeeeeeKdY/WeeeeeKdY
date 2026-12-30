#!/usr/bin/env python3
"""Render one glass card SVG per entry in cards.yml, then rewrite the README block.

    python3 scripts/gen_cards.py

Text is converted to outlines with the bundled Inter, so the SVGs need no font on GitHub.
"""
import os
import re

import yaml
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARDS = os.path.join(ROOT, "assets", "cards")
FONTS = os.path.join(ROOT, "assets", "fonts")
README = os.path.join(ROOT, "README.md")

# ---------------------------------------------------------------- card geometry
W, H = 880, 68          # each card image is 880 wide (fits GitHub's README column)
X0, RW = 22, 836        # the rounded card itself, with a 22px side margin
R = 16

BG1, BG2 = "#0B1030", "#141C48"
LABEL = "#7C8FC7"
NAME = "#FFFFFF"
DESC = "#9FB2DF"
BADGE_TXT = "#C8D4F5"


class Face:
    def __init__(self, path):
        f = TTFont(path)
        self.gs = f.getGlyphSet()
        self.cmap = f.getBestCmap()
        self.upem = f["head"].unitsPerEm
        self.hmtx = f["hmtx"]

    def glyph(self, ch):
        return self.cmap.get(ord(ch)) or self.cmap.get(ord(" "))

    def width(self, s, size, tracking=0.0):
        k = size / self.upem
        return sum(self.hmtx[self.glyph(c)][0] * k + tracking for c in s) - (tracking if s else 0)

    def text(self, s, size, fill, x, y, anchor="start", tracking=0.0):
        k = size / self.upem
        total = self.width(s, size, tracking)
        if anchor == "middle":
            x -= total / 2
        elif anchor == "end":
            x -= total
        pos, off = [], 0.0
        for ch in s:
            gn = self.glyph(ch)
            pos.append((gn, off))
            off += self.hmtx[gn][0] * k + tracking
        parts = []
        for gn, o in pos:
            pen = SVGPathPen(self.gs)
            self.gs[gn].draw(pen)
            d = pen.getCommands()
            if d:
                parts.append(f'<path transform="translate({o / k:.1f} 0)" d="{d}"/>')
        return (f'<g transform="translate({x:.2f} {y:.2f}) scale({k:.5f} {-k:.5f})" fill="{fill}">'
                + "".join(parts) + "</g>")


f_name = Face(os.path.join(FONTS, "Inter-600.ttf"))
f_desc = Face(os.path.join(FONTS, "Inter-400.ttf"))


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def card_svg(name, desc, badge):
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'''<defs>
  <linearGradient id="glass" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.11"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0.05"/>
  </linearGradient>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{BG1}"/><stop offset="1" stop-color="{BG2}"/>
  </linearGradient>
  <linearGradient id="lip" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/><stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0.35"/>
    <stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="shine" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/><stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0.09"/>
    <stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/>
  </linearGradient>
  <clipPath id="clip"><rect x="{X0}" y="0" width="{RW}" height="{H}" rx="{R}"/></clipPath>
</defs>''']

    p.append(f'<rect x="{X0}" y="0" width="{RW}" height="{H}" rx="{R}" fill="url(#bg)"/>')
    p.append(f'<rect x="{X0}" y="0" width="{RW}" height="{H}" rx="{R}" fill="url(#glass)"/>')
    p.append(f'<rect x="{X0 + R}" y="0" width="{RW - 2 * R}" height="1" fill="url(#lip)"/>')
    p.append(f'<rect x="{X0 + 0.5}" y="0.5" width="{RW - 1}" height="{H - 1}" rx="{R - 0.5}" fill="none" '
             f'stroke="rgba(255,255,255,0.16)"/>')

    p.append(f_name.text(name, 19, NAME, X0 + 22, 30))
    p.append(f_desc.text(desc, 13.5, DESC, X0 + 22, 54))

    if badge:
        tw = f_desc.width(badge, 12.5, 0.3)
        bw, bh = tw + 22, 24
        bx, by = X0 + RW - 20 - bw, 12
        p.append(f'<rect x="{bx:.2f}" y="{by}" width="{bw:.2f}" height="{bh}" rx="{bh / 2}" '
                 f'fill="rgba(255,255,255,0.09)" stroke="rgba(255,255,255,0.16)"/>')
        p.append(f_desc.text(badge, 12.5, BADGE_TXT, bx + bw / 2, by + 16.5, anchor="middle", tracking=0.3))

    # slow sheen, so the card feels alive
    p.append('<g clip-path="url(#clip)">'
             f'<rect x="{X0 - 320}" y="0" width="300" height="{H}" fill="url(#shine)">'
             f'<animate attributeName="x" values="{X0 - 320};{X0 + RW}" dur="5.5s" repeatCount="indefinite"/></rect></g>')

    p.append("</svg>")
    return "".join(p)


def build():
    data = yaml.safe_load(open(os.path.join(ROOT, "cards.yml"), encoding="utf-8"))
    groups = [("OWN PROJECTS", data.get("own_projects") or []),
              ("CONTRIBUTIONS", data.get("contributions") or [])]

    os.makedirs(CARDS, exist_ok=True)
    for old in os.listdir(CARDS):
        if old.endswith(".svg"):
            os.remove(os.path.join(CARDS, old))

    block = []
    for title, entries in groups:
        if not entries:
            continue
        block.append(f"\n**{title}**\n")
        for e in entries:
            s = slug(e["name"])
            svg = card_svg(e["name"], e.get("desc", ""), e.get("badge", ""))
            open(os.path.join(CARDS, s + ".svg"), "w").write(svg)
            alt = f'{e["name"]} — {e.get("desc", "")}'.replace('"', "&quot;")
            block.append(
                f'<p align="center"><a href="{e["url"]}">'
                f'<img src="assets/cards/{s}.svg" width="{W}" alt="{alt}"></a></p>\n')
    block.append("")

    text = open(README, encoding="utf-8").read()
    new, n = re.subn(r"<!-- cards:start -->.*?<!-- cards:end -->",
                     "<!-- cards:start -->\n" + "\n".join(block) + "\n<!-- cards:end -->",
                     text, flags=re.S)
    if n == 0:
        print("README has no <!-- cards:start --> ... <!-- cards:end --> block, skipping rewrite")
    else:
        open(README, "w", encoding="utf-8").write(new)
        print("README cards block rewritten")
    print("cards:", sum(len(g[1]) for g in groups))


if __name__ == "__main__":
    build()
