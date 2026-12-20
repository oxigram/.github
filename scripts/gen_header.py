"""Build profile/assets/header-{light,dark}.svg with all text outlined to paths."""
import sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

FONTS = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

_cache = {}
def font(name, wght):
    key = (name, wght)
    if key not in _cache:
        f = TTFont(FONTS / f"{name}.ttf")
        _cache[key] = instantiateVariableFont(f, {"wght": wght})
    return _cache[key]

def text_path(name, wght, s, x, y, size, tracking=0.0):
    """Return (d, advance_width_px). tracking in em."""
    f = font(name, wght)
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    upm = f["head"].unitsPerEm
    scale = size / upm
    pen = SVGPathPen(gs)
    cx = 0.0
    for i, ch in enumerate(s):
        g = cmap.get(ord(ch))
        if g is None:
            raise SystemExit(f"missing glyph {ch!r} in {name}")
        tp = TransformPen(pen, (scale, 0, 0, -scale, x + cx, y))
        gs[g].draw(tp)
        cx += gs[g].width * scale
        if i < len(s) - 1:
            cx += tracking * size
    return pen.getCommands(), cx

def text_bounds(name, wght, s, size, tracking=0.0):
    """Ink bbox (xmin, ymin, xmax, ymax) in px for text drawn at origin, y down."""
    from fontTools.pens.boundsPen import BoundsPen
    f = font(name, wght)
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    scale = size / f["head"].unitsPerEm
    pen = BoundsPen(gs)
    cx = 0.0
    for i, ch in enumerate(s):
        g = cmap[ord(ch)]
        gs[g].draw(TransformPen(pen, (scale, 0, 0, -scale, cx, 0)))
        cx += gs[g].width * scale + (tracking * size if i < len(s) - 1 else 0)
    return pen.bounds

def cap_height(name, wght, size):
    f = font(name, wght)
    return f["OS/2"].sCapHeight * size / f["head"].unitsPerEm

def x_height(name, wght, size):
    f = font(name, wght)
    return f["OS/2"].sxHeight * size / f["head"].unitsPerEm

def fmt(d):
    # trim float noise
    import re
    return re.sub(r"(\d+\.\d{2})\d+", r"\1", d)

W, H = 1280, 400

THEMES = {
    "light": dict(bg="#F4EFE9", card="#FFFFFF", ink="#1A1410", muted="#5C4F45",
                  oxi="#B7410E", tile="#B7410E", plane="#FFF8F1", line="#D6CBBF",
                  hex="#B7410E", hexop="0.10", chip="#E8DFD5"),
    "dark":  dict(bg="#0F0B08", card="#1A1410", ink="#F4EFE9", muted="#A8998C",
                  oxi="#F07A3A", tile="#D9581A", plane="#1A1410", line="#3A2F27",
                  hex="#F07A3A", hexop="0.12", chip="#2A211B"),
}

# Mark geometry from the Oxigram logo artifact (viewBox 0 0 100 100)
FLAME = "M0 1 C-7 1 -9.5 -5 -6.5 -10.5 C-4.5 -14 -4.5 -17.5 -5.5 -21 C-1 -18.5 2.5 -14.5 2.5 -10 C3.5 -12 5 -13.5 7 -14.5 C9 -9 8 -2.5 4.5 -0.2 C3 0.6 1.5 1 0 1 Z"
def mark(t, x, y, size):
    s = size / 100
    return f'''<g transform="translate({x} {y}) scale({s})">
    <path d="M50 7 L87 28.5 L87 71.5 L50 93 L13 71.5 L13 28.5 Z" fill="{t['tile']}" stroke="{t['tile']}" stroke-width="10" stroke-linejoin="round"/>
    <path transform="translate(40 61) rotate(-137)" d="{FLAME}" fill="{t['plane']}" opacity="0.45"/>
    <path transform="translate(40 61) rotate(-137) scale(0.55)" d="{FLAME}" fill="{t['plane']}" opacity="0.9"/>
    <path d="M24 52 L76 28 L46 60 Z" fill="{t['plane']}"/>
    <path d="M46 60 L76 28 L60 74 Z" fill="{t['plane']}" opacity="0.72"/>
    <path d="M46 60 L44 74 L52 67 Z" fill="{t['plane']}" opacity="0.5"/>
  </g>'''

def hexagon(cx, cy, r):
    import math
    pts = []
    for k in range(6):
        a = math.radians(60 * k - 90)
        pts.append(f"{cx + r*math.cos(a):.1f} {cy + r*math.sin(a):.1f}")
    return "M" + " L".join(pts) + " Z"

def hex_field(t):
    """Honeycomb of nut outlines on the right, fading left via mask."""
    import math
    r = 34
    dx = r * math.sqrt(3)
    dy = r * 1.5
    out = []
    row = 0
    y = -10
    while y < H + r:
        off = (dx / 2) if row % 2 else 0
        x = 700 + off
        while x < W + r:
            out.append(hexagon(x, y, r - 4))
            x += dx
        y += dy
        row += 1
    return " ".join(out)

def build(name, t):
    pad = 28
    # Wordmark: "oxi" + "gram", Space Grotesk 700, tracking -0.05em
    size = 132
    tag_size = 26
    tag_gap = 52            # wordmark baseline -> tagline baseline
    inset = 56              # horizontal inset inside the card
    edge = 44               # card edge -> top/bottom text rows
    card_top, card_bot = pad, H - pad
    tag = "The Pyrogram API you know, rebuilt in Rust."

    # Top row: eyebrow (left) and url (right), cap tops `edge` below the card top.
    eyebrow = "PYRO \u2192 OXI  \u00b7  TELEGRAM MTPROTO  \u00b7  RUST CORE"
    eye_size = 14
    eye_base = card_top + edge + cap_height("JetBrainsMono", 500, eye_size)

    # Main group: the text block runs from the top of the wordmark ink (the i dot)
    # to the tagline baseline. The mark is as tall as that block and centred on it.
    wb = text_bounds("SpaceGrotesk", 700, "oxigram", size, -0.05)
    block_h = -wb[1] + tag_gap
    mark_size = block_h / 0.96          # hexagon + stroke ink spans y 2..98 of the 100 box
    # Centre the group between the top row and the card bottom.
    region_top = eye_base + 24
    region_bot = card_bot - edge
    block_top = (region_top + region_bot) / 2 - block_h / 2
    base_y = block_top - wb[1]
    tag_base = base_y + tag_gap
    mark_x = pad + inset - mark_size * 0.08   # hexagon ink (with stroke) spans x 8..92
    mark_y = block_top - mark_size * 0.02
    word_x = mark_x + mark_size * 0.92 + 36 - wb[0]
    d_oxi, w_oxi = text_path("SpaceGrotesk", 700, "oxi", word_x, base_y, size, -0.05)
    d_gram, w_gram = text_path("SpaceGrotesk", 700, "gram", word_x + w_oxi - 0.05 * size, base_y, size, -0.05)
    tb = text_bounds("SpaceGrotesk", 400, tag, tag_size)
    d_tag, _ = text_path("SpaceGrotesk", 400, tag, word_x + wb[0] - tb[0], tag_base, tag_size, 0)

    eb = text_bounds("JetBrainsMono", 500, eyebrow, eye_size, 0.08)
    d_eye, _ = text_path("JetBrainsMono", 500, eyebrow, pad + inset - eb[0], eye_base, eye_size, 0.08)
    ub = text_bounds("JetBrainsMono", 500, "oxigram.dev", eye_size, 0.04)
    d_url, _ = text_path("JetBrainsMono", 500, "oxigram.dev", W - pad - inset - ub[2], eye_base, eye_size, 0.04)

    # Install chip: right edge on the url's right edge, its text baseline on the tagline's.
    chip_txt = "$ pip install oxigram"
    chip_size = 17
    cb = text_bounds("JetBrainsMono", 500, chip_txt, chip_size)
    chip_padx = 22
    chip_w = (cb[2] - cb[0]) + 2 * chip_padx
    chip_x = W - pad - inset - chip_w
    xh = x_height("JetBrainsMono", 500, chip_size)
    ch = cap_height("JetBrainsMono", 500, chip_size)
    chip_h = 46
    chip_y = tag_base - ch / 2 - chip_h / 2
    chip_base = tag_base
    tx = chip_x + chip_padx - cb[0]
    d_chip, _ = text_path("JetBrainsMono", 500, chip_txt, tx, chip_base, chip_size, 0)
    d_dollar, _ = text_path("JetBrainsMono", 500, "$", tx, chip_base, chip_size, 0)

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
  <title id="t">oxigram</title>
  <desc id="d">The Pyrogram API you know, rebuilt in Rust. pip install oxigram</desc>
  <defs>
    <clipPath id="card"><rect x="{pad}" y="{pad}" width="{W-2*pad}" height="{H-2*pad}" rx="28"/></clipPath>
    <linearGradient id="fade" x1="0" x2="1" y1="0" y2="0">
      <stop offset="0.5" stop-color="#fff" stop-opacity="0"/>
      <stop offset="0.85" stop-color="#fff" stop-opacity="1"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.18" cy="0.5" r="0.5">
      <stop offset="0" stop-color="{t['oxi']}" stop-opacity="0.10"/>
      <stop offset="1" stop-color="{t['oxi']}" stop-opacity="0"/>
    </radialGradient>
    <mask id="m"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>
  </defs>
  <rect width="{W}" height="{H}" fill="{t['bg']}"/>
  <g clip-path="url(#card)">
    <rect x="{pad}" y="{pad}" width="{W-2*pad}" height="{H-2*pad}" fill="{t['card']}"/>
    <rect x="{pad}" y="{pad}" width="{W-2*pad}" height="{H-2*pad}" fill="url(#glow)"/>
    <path d="{hex_field(t)}" fill="none" stroke="{t['hex']}" stroke-opacity="{t['hexop']}" stroke-width="1.5" mask="url(#m)"/>
  </g>
  <rect x="{pad+0.5}" y="{pad+0.5}" width="{W-2*pad-1}" height="{H-2*pad-1}" rx="28" fill="none" stroke="{t['line']}"/>
  <path d="{fmt(d_eye)}" fill="{t['muted']}"/>
  <path d="{fmt(d_url)}" fill="{t['muted']}"/>
  {mark(t, mark_x, mark_y, mark_size)}
  <path d="{fmt(d_oxi)}" fill="{t['oxi']}"/>
  <path d="{fmt(d_gram)}" fill="{t['ink']}"/>
  <path d="{fmt(d_tag)}" fill="{t['muted']}"/>
  <rect x="{chip_x}" y="{chip_y}" width="{chip_w}" height="{chip_h}" rx="12" fill="{t['chip']}"/>
  <path d="{fmt(d_chip)}" fill="{t['ink']}"/>
  <path d="{fmt(d_dollar)}" fill="{t['oxi']}"/>
</svg>
'''
    (OUT / f"header-{name}.svg").write_text(svg)

for n, t in THEMES.items():
    build(n, t)
print("ok")
