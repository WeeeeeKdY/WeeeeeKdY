#!/usr/bin/env python3
"""Render one card SVG per entry in cards.yml, then rewrite the README block.

    python3 scripts/gen_cards.py

Text is converted to outlines, so the SVGs need no font on GitHub.
Each card fades and rises in on load (staggered), and the last one says "loading more".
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

W = 880          # image width (fits GitHub's README column)
CARD_H = 68      # the card itself
H = 80           # image height: 12px of headroom for the rise-in
X0, RW = 22, 836
R = 16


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


F = {
    "name": Face(os.path.join(FONTS, "Inter-600.ttf")),
    "desc": Face(os.path.join(FONTS, "Inter-400.ttf")),
    "pixel": Face(os.path.join(FONTS, "PressStart2P.ttf")) if os.path.exists(
        os.path.join(FONTS, "PressStart2P.ttf")) else None,
}

# ---------------------------------------------------------------- styles
STYLES = {
    "glass": dict(
        bg1="#0B1030", bg2="#141C48", glass=0.11, glass2=0.05,
        stroke="rgba(255,255,255,0.16)", lip="rgba(255,255,255,0.35)",
        name="#FFFFFF", desc="#9FB2DF", badge_txt="#C8D4F5",
        badge_bg="rgba(255,255,255,0.09)", badge_stroke="rgba(255,255,255,0.16)",
        name_font="name", name_size=19, upper=False, accent=None,
    ),
    "arcade": dict(
        bg1="#0A0E27", bg2="#101736", glass=0.05, glass2=0.02,
        stroke="rgba(255,255,255,0.22)", lip="rgba(255,224,102,0.55)",
        name="#FFE066", desc="#AFC1FF", badge_txt="#0A0E27",
        badge_bg="#FFE066", badge_stroke="rgba(0,0,0,0.25)",
        name_font="pixel", name_size=13, upper=True, accent="#FFE066",
    ),
    "paper": dict(
        bg1="#FFFCF4", bg2="#FDF7E8", glass=0.0, glass2=0.0,
        stroke="rgba(120,96,40,0.22)", lip="rgba(255,255,255,0.9)",
        name="#14110C", desc="#6E6553", badge_txt="#8B7F63",
        badge_bg="#F4ECD8", badge_stroke="rgba(120,96,40,0.22)",
        name_font="name", name_size=19, upper=False, accent=None,
    ),
    "neon": dict(
        bg1="#070A1F", bg2="#0C1238", glass=0.08, glass2=0.03,
        stroke="url(#neon)", lip="rgba(140,180,255,0.5)",
        name="#FFFFFF", desc="#9FB2DF", badge_txt="#DCE6F8",
        badge_bg="rgba(90,140,255,0.18)", badge_stroke="rgba(120,170,255,0.45)",
        name_font="name", name_size=19, upper=False, accent="#7B9BFF",
    ),
}


_THEME = {}


def _style(name):
    """A preset with the yaml `theme:` block merged on top."""
    st = dict(STYLES.get(name, STYLES["glass"]))
    st.update({k: v for k, v in _THEME.items() if v is not None})
    if "font" in st:                      # shorthand: font: pixel | sans
        st["name_font"] = "pixel" if st["font"] == "pixel" else "name"
    return st


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _defs(st):
    return f'''<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="0.6" y2="1">
    <stop offset="0" stop-color="{st["bg1"]}"/><stop offset="1" stop-color="{st["bg2"]}"/>
  </linearGradient>
  <linearGradient id="glass" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#FFFFFF" stop-opacity="{st["glass"]}"/>
    <stop offset="1" stop-color="#FFFFFF" stop-opacity="{st["glass2"]}"/>
  </linearGradient>
  <linearGradient id="lip" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{st["lip"]}" stop-opacity="0"/>
    <stop offset="0.5" stop-color="{st["lip"]}"/><stop offset="1" stop-color="{st["lip"]}" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="shine" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/>
    <stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0.09"/>
    <stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="neon" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#5B8CFF"/><stop offset="1" stop-color="#A98BFF"/>
  </linearGradient>
  <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#5B8CFF"/><stop offset="1" stop-color="#A98BFF"/>
  </linearGradient>
  <clipPath id="clip"><rect x="{X0}" y="0" width="{RW}" height="{CARD_H}" rx="{st.get("radius", R)}"/></clipPath>
</defs>'''


def _rise(idx):
    """fade + rise-in, staggered by card index"""
    d = 0.18 + idx * 0.14
    return (f'<g opacity="0">'
            f'<animate attributeName="opacity" values="0;1" dur="0.5s" begin="{d:.2f}s" fill="freeze"/>'
            f'<animateTransform attributeName="transform" type="translate" values="0 12;0 0" '
            f'dur="0.5s" begin="{d:.2f}s" fill="freeze" calcMode="spline" '
            f'keySplines="0.2 0.8 0.2 1" keyTimes="0;1"/>')


def card_svg(name, desc, badge, idx=0, style="glass"):
    st = _style(style)
    r = st.get("radius", R)
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         _defs(st), _rise(idx)]

    if st["accent"]:
        p.append('<g clip-path="url(#clip)">'
                 f'<rect x="{X0}" y="0" width="5" height="{CARD_H}" fill="{st["accent"]}" opacity="0.95"/></g>')

    p.append(f'<rect x="{X0}" y="0" width="{RW}" height="{CARD_H}" rx="{r}" fill="url(#bg)"/>')
    p.append(f'<rect x="{X0}" y="0" width="{RW}" height="{CARD_H}" rx="{r}" fill="url(#glass)"/>')
    p.append(f'<rect x="{X0 + r}" y="0" width="{RW - 2 * r}" height="1" fill="url(#lip)"/>')
    p.append(f'<rect x="{X0 + 0.5}" y="0.5" width="{RW - 1}" height="{CARD_H - 1}" rx="{r - 0.5}" '
             f'fill="none" stroke="{st["stroke"]}" stroke-width="1"/>')

    label = name.upper() if st["upper"] else name
    f_name = F[st["name_font"]] or F["name"]
    f_off = 36 if st["name_font"] == "pixel" else 30
    p.append(f_name.text(label, st["name_size"], st["name"], X0 + 24, f_off))
    p.append(F["desc"].text(desc, 13.5, st["desc"], X0 + 24, 54))

    if badge:
        tw = F["desc"].width(badge, 12.5, 0.3)
        bw, bh = tw + 22, 24
        bx, by = X0 + RW - 20 - bw, 12
        p.append(f'<rect x="{bx:.2f}" y="{by}" width="{bw:.2f}" height="{bh}" rx="{bh / 2}" '
                 f'fill="{st["badge_bg"]}" stroke="{st["badge_stroke"]}"/>')
        p.append(F["desc"].text(badge, 12.5, st["badge_txt"], bx + bw / 2, by + 16.5,
                                anchor="middle", tracking=0.3))

    # slow sheen sweep
    p.append('<g clip-path="url(#clip)">'
             f'<rect x="{X0 - 320}" y="0" width="300" height="{CARD_H}" fill="url(#shine)">'
             f'<animate attributeName="x" values="{X0 - 320};{X0 + RW}" dur="5.5s" '
             f'repeatCount="indefinite"/></rect></g>')
    p.append("</g></svg>")
    return "".join(p)


def loading_svg(idx=0, style="glass"):
    """The trailing card: dashed outline, animated dots, a bar that keeps loading."""
    st = _style(style)
    r = st.get("radius", R)
    dark = style != "paper"
    # theme-safe: these two read on GitHub's dark AND light backgrounds
    line = "rgba(124,143,199,0.45)" if dark else "rgba(120,96,40,0.45)"
    track = "rgba(124,143,199,0.18)" if dark else "rgba(120,96,40,0.14)"
    txt = "#7C8FC7" if dark else "#8B7F63"
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         _defs(st), _rise(idx)]
    p.append(f'<rect x="{X0 + 0.5}" y="0.5" width="{RW - 1}" height="{CARD_H - 1}" rx="{r - 0.5}" '
             f'fill="none" stroke="{line}" stroke-width="1" stroke-dasharray="6 6"/>')
    p.append(F["desc"].text("loading more", 13.5, txt, X0 + 24, 40, tracking=0.2))
    for i in range(3):
        p.append(f'<circle cx="{X0 + 130 + i * 11}" cy="35" r="2.4" fill="{txt}" opacity="0.25">'
                 f'<animate attributeName="opacity" values="0.25;1;0.25" dur="1.2s" '
                 f'begin="{i * 0.18}s" repeatCount="indefinite" calcMode="discrete"/></circle>')
    # progress bar along the bottom inside edge
    p.append('<g clip-path="url(#clip)">'
             f'<rect x="{X0}" y="{CARD_H - 3}" width="{RW}" height="3" fill="{track}"/>'
             f'<rect x="{X0 - 240}" y="{CARD_H - 3}" width="240" height="3" fill="url(#bar)" opacity="0.9">'
             f'<animate attributeName="x" values="{X0 - 240};{X0 + RW}" dur="1.9s" repeatCount="indefinite"/></rect>')
    p.append("</g></g></svg>")
    return "".join(p)



def md_block(mode, groups):
    """非图片的几种写法，全靠 cards.yml 一份数据。"""
    out = []
    if mode == "quote":
        for title, entries in groups:
            if not entries:
                continue
            out.append(f"\n**{title}**\n\n")
            for e in entries:
                badge = f' `{e["badge"]}`' if e.get("badge") else ""
                out.append(f'> **[{e["name"]}]({e["url"]})**{badge}<br>\n> {e.get("desc", "")}\n\n')
    elif mode == "table":
        for title, entries in groups:
            if not entries:
                continue
            out.append(f"\n**{title}**\n\n| | |\n|:--|:--|\n")
            for e in entries:
                badge = f' `{e["badge"]}`' if e.get("badge") else ""
                out.append(f'| **[{e["name"]}]({e["url"]})**{badge} | {e.get("desc", "")} |\n')
            out.append("\n")
    elif mode == "hud":
        for i, (title, entries) in enumerate(groups, 1):
            if not entries:
                continue
            out.append(f"\n## `{i}UP` — {title}\n\n")
            for e in entries:
                badge = f' `{e["badge"]}`' if e.get("badge") else ""
                out.append(f'**[{e["name"]}]({e["url"]})**{badge} — {e.get("desc", "")}\n\n')
    else:  # text
        for title, entries in groups:
            if not entries:
                continue
            out.append(f"\n**{title}**\n\n")
            for e in entries:
                badge = f' `{e["badge"]}`' if e.get("badge") else ""
                out.append(f'- **[{e["name"]}]({e["url"]})**{badge} — {e.get("desc", "")}\n')
            out.append("\n")
    return "".join(out)


def build(style=None):
    global _THEME
    data = yaml.safe_load(open(os.path.join(ROOT, "cards.yml"), encoding="utf-8")) or {}
    style = style or data.get("style", "glass")
    mode = (data.get("mode") or "cards").lower()
    _THEME = dict(data.get("theme") or {})
    groups = [("OWN PROJECTS", data.get("own_projects") or []),
              ("CONTRIBUTIONS", data.get("contributions") or [])]

    os.makedirs(CARDS, exist_ok=True)
    for old in os.listdir(CARDS):
        if old.endswith(".svg"):
            os.remove(os.path.join(CARDS, old))

    block, idx = [], 0

    if mode != "cards":
        # 不用图片：table / quote / hud / text 都是纯 markdown，照样能点
        block.append(md_block(mode, groups))
    else:
        for title, entries in groups:
            if not entries:
                continue
            block.append(f"\n**{title}**\n")
            for e in entries:
                s = slug(e["name"])
                svg = card_svg(e["name"], e.get("desc", ""), e.get("badge", ""), idx, style)
                open(os.path.join(CARDS, s + ".svg"), "w").write(svg)
                alt = f'{e["name"]} — {e.get("desc", "")}'.replace('"', "&quot;")
                block.append(f'<p align="center"><a href="{e["url"]}">'
                             f'<img src="assets/cards/{s}.svg" width="{W}" alt="{alt}"></a></p>\n')
                idx += 1

        last = (data.get("contributions") or data.get("own_projects") or [None])[-1]
        if data.get("loading_more", True) and last:
            group = "contributions" if data.get("contributions") else "own_projects"
            if not (group == "contributions" and not data.get("contributions")):
                open(os.path.join(CARDS, "loading.svg"), "w").write(loading_svg(idx, style))
                block.append(f'<p align="center"><img src="assets/cards/loading.svg" width="{W}" '
                             f'alt="loading more"></p>\n')

    text = open(README, encoding="utf-8").read()
    new, n = re.subn(r"<!-- cards:start -->.*?<!-- cards:end -->",
                     "<!-- cards:start -->\n" + "".join(block) + "<!-- cards:end -->",
                     text, flags=re.S)
    if n:
        open(README, "w", encoding="utf-8").write(new)
        print("README cards block rewritten")
    print("cards:", idx, "style:", style, "mode:", mode)


if __name__ == "__main__":
    build()
