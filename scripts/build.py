"""Builds the profile README SVGs (light and dark).

Usage: python3 scripts/build.py
Output: assets/*.svg (stats come from scripts/stats.py)
"""

import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets"

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "dark": dict(
        text="#e6edf3", muted="#8b949e", faint="#30363d", line="#21262d",
        accent="#3fb950", panel="#0d1117", chip="#161b22",
    ),
    "light": dict(
        text="#1f2328", muted="#59636e", faint="#d1d9e0", line="#e4e8ec",
        accent="#1a7f37", panel="#ffffff", chip="#f6f8fa",
    ),
}

# Classes de cobertura (inspiradas na legenda do MapBiomas)
FOREST, SECONDARY, PASTURE, SOY, WATER, URBAN, SAVANNA = range(7)
CLASS_COLOR = {
    FOREST: "#1f8d49",
    SECONDARY: "#7dc975",
    PASTURE: "#edde8e",
    SOY: "#f5b3c8",
    WATER: "#4d8fe0",
    URBAN: "#d4271e",
    SAVANNA: "#5fb35f",
}
CLASS_LABEL = [
    (FOREST, "forest"),
    (PASTURE, "pasture"),
    (SOY, "agriculture"),
    (SECONDARY, "secondary vegetation"),
    (WATER, "water"),
    (URBAN, "urban area"),
]


def svg(w, h, body, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{title}">'
        f"<title>{title}</title>{body}</svg>\n"
    )


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------------------------------------------------------------------------
# Simulação de paisagem: estrada em espinha de peixe avançando sobre a floresta
# ---------------------------------------------------------------------------

COLS, ROWS = 22, 13
YEARS = ["1985", "2000", "2010", "2024"]


def landscape(COLS=COLS, ROWS=ROWS, seed=7, river_col=16):
    rnd = random.Random(seed)
    river = set()
    prev = None
    for r in range(ROWS):
        c = int(round(river_col + 2.2 * math.sin(r / 2.3) + 0.6 * math.sin(r * 1.3)))
        river.add((r, c))
        if prev is not None:
            for cc in range(min(prev, c), max(prev, c) + 1):
                river.add((r, cc))
        prev = c
    road_row = 6
    branches = [3, 8, 12]

    def dist(r, c):
        d = abs(r - road_row) + max(0, c - 13) * 1.5
        for b in branches:
            if c <= 14:
                d = min(d, abs(c - b) + max(0, -1) * 0)
        return d

    noise = {(r, c): rnd.random() for r in range(ROWS) for c in range(COLS)}
    town = {(road_row, 0), (road_row, 1), (road_row - 1, 0), (road_row + 1, 0)}

    def near_river(r, c):
        return any((r + dr, c + dc) in river for dr in (-1, 0, 1) for dc in (-1, 0, 1))

    frames = []
    for k in range(4):
        g = {}
        for r in range(ROWS):
            for c in range(COLS):
                n = noise[(r, c)]
                cls = SAVANNA if (r < 2 and c > 18 and n > 0.4) else FOREST
                if (r, c) in river:
                    cls = WATER
                elif near_river(r, c):
                    cls = FOREST  # mata ciliar preservada
                else:
                    d = dist(r, c) + n * 2.4 + c * 0.22
                    reach = [0, 2.4, 3.7, 5.0][k]
                    if d < reach:
                        cls = PASTURE
                        if k >= 2 and c < 11 and n < [0, 0, 0.25, 0.45][k] and abs(r - road_row) > 0:
                            cls = SOY
                        if k == 3 and 0.55 < n < 0.7 and d > 3.6:
                            cls = SECONDARY
                if (r, c) in town or (k >= 2 and (r, c) in {(road_row, 2), (road_row - 1, 1)}) or (
                    k >= 3 and (r, c) in {(road_row + 1, 1), (road_row, 3), (road_row - 2, 0)}
                ):
                    cls = URBAN
                g[(r, c)] = cls
        frames.append(g)
    return frames


def header(theme):
    t = THEMES[theme]
    W, H = 1200, 420
    cell, gap = 18, 4
    gx, gy = 668, 62
    gw, gh = COLS * (cell + gap) - gap, ROWS * (cell + gap) - gap
    T = 16.0
    frames = landscape()

    parts = []
    parts.append(
        "<defs>"
        f'<linearGradient id="scan" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{t["accent"]}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0.55"/></linearGradient>'
    )
    for k in range(1, 4):
        t0 = k * 4.0
        kt = f"0;{t0 / T:.4f};{(t0 + 1.2) / T:.4f};1"
        parts.append(
            f'<clipPath id="reveal{k}"><rect x="{gx - 2}" y="{gy - 2}" width="{gw + 4}" height="0">'
            f'<animate attributeName="height" dur="{T}s" repeatCount="indefinite" '
            f'values="0;0;{gh + 4};{gh + 4}" keyTimes="{kt}"/></rect></clipPath>'
        )
    parts.append("</defs>")

    # Texto à esquerda
    parts.append(
        f'<g font-family="{MONO}" font-size="13" fill="{t["muted"]}" letter-spacing="1.5">'
        f'<circle cx="86" cy="104" r="4" fill="{t["accent"]}">'
        f'<animate attributeName="opacity" values="1;0.25;1" dur="2.4s" repeatCount="indefinite"/></circle>'
        f'<text x="100" y="109">BELÉM · BRAZIL   1°27′S  48°30′W</text></g>'
    )
    parts.append(
        f'<text x="80" y="188" font-family="{SANS}" font-size="68" font-weight="700" '
        f'letter-spacing="-2.5" fill="{t["text"]}">João Siqueira</text>'
    )
    parts.append(
        f'<g font-family="{SANS}" font-size="21" fill="{t["muted"]}">'
        f'<text x="82" y="234">Environmental engineer working on remote sensing,</text>'
        f'<text x="82" y="263">Earth Engine and geospatial data at scale.</text></g>'
    )
    parts.append(f'<rect x="82" y="296" width="44" height="3" rx="1.5" fill="{t["accent"]}"/>')
    parts.append(
        f'<text x="82" y="330" font-family="{MONO}" font-size="13" letter-spacing="1.2" fill="{t["muted"]}">'
        f"MAPBIOMAS · EARTH ENGINE · GOOGLE CLOUD · LIDAR</text>"
    )

    # Grade de pixels
    def rects(g, only=None):
        out = []
        for (r, c), cls in g.items():
            if only is not None and only.get((r, c)) == cls:
                continue
            x = gx + c * (cell + gap)
            y = gy + r * (cell + gap)
            out.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="4" fill="{CLASS_COLOR[cls]}"/>')
        return "".join(out)

    parts.append(f"<g>{rects(frames[0])}</g>")
    for k in range(1, 4):
        parts.append(
            f'<g clip-path="url(#reveal{k})">'
            f'<animate attributeName="opacity" dur="{T}s" repeatCount="indefinite" '
            f'values="1;1;0" keyTimes="0;{15.3 / T:.4f};1"/>'
            f"{rects(frames[k], frames[k - 1])}</g>"
        )

    # Linha de varredura do satélite
    top, bot = gy - 2, gy + gh - 40
    ys, ops, kts = [], [], []
    for k in range(1, 4):
        t0 = k * 4.0
        kts += [t0 - 0.05, t0, t0 + 1.2, t0 + 1.25]
        ys += [top, top, bot + 40, bot + 40]
        ops += [0, 1, 1, 0]
    kts = [0] + kts + [T]
    ys = [top] + ys + [top]
    ops = [0] + ops + [0]
    ktxt = ";".join(f"{x / T:.4f}" for x in kts)
    parts.append(
        f'<rect x="{gx - 6}" y="{top}" width="{gw + 12}" height="40" fill="url(#scan)" opacity="0">'
        f'<animate attributeName="y" dur="{T}s" repeatCount="indefinite" '
        f'values="{";".join(str(v - 40) for v in ys)}" keyTimes="{ktxt}"/>'
        f'<animate attributeName="opacity" dur="{T}s" repeatCount="indefinite" '
        f'values="{";".join(str(v) for v in ops)}" keyTimes="{ktxt}"/></rect>'
    )

    # Ano corrente
    lx = gx + gw
    for k, year in enumerate(YEARS):
        on = k * 4.0 + (0.6 if k else 0)
        off = (k + 1) * 4.0 + 0.6 if k < 3 else T
        if k == 0:
            vals, kt = "1;0;1", f"0;{4.6 / T:.4f};{15.6 / T:.4f}"
        else:
            vals, kt = "0;1;0", f"0;{on / T:.4f};{off / T:.4f}"
            if k == 3:
                vals, kt = "0;1;0", f"0;{on / T:.4f};{15.6 / T:.4f}"
        parts.append(
            f'<text x="{lx}" y="{gy - 20}" text-anchor="end" font-family="{MONO}" font-size="13" '
            f'letter-spacing="1.5" fill="{t["text"]}" opacity="{1 if k == 0 else 0}">{year}'
            f'<animate attributeName="opacity" dur="{T}s" repeatCount="indefinite" calcMode="discrete" '
            f'values="{vals}" keyTimes="{kt}"/></text>'
        )
    parts.append(
        f'<text x="{gx}" y="{gy - 20}" font-family="{MONO}" font-size="13" letter-spacing="1.5" '
        f'fill="{t["muted"]}">LAND USE AND LAND COVER</text>'
    )

    # Legenda
    for i, (cls, label) in enumerate(CLASS_LABEL):
        lx = gx + (i % 3) * 164
        ly = gy + gh + 30 + (i // 3) * 22
        parts.append(
            f'<rect x="{lx}" y="{ly - 9}" width="10" height="10" rx="2.5" fill="{CLASS_COLOR[cls]}"/>'
            f'<text x="{lx + 16}" y="{ly}" font-family="{MONO}" font-size="11" fill="{t["muted"]}">{label}</text>'
        )

    return svg(W, H, "".join(parts), "João Siqueira, environmental engineer")


# ---------------------------------------------------------------------------
# Divisor de seção
# ---------------------------------------------------------------------------

def divider(theme, num, label):
    t = THEMES[theme]
    W, H = 1200, 60
    lw = len(label) * 8.4 + 60
    body = (
        f'<text x="2" y="36" font-family="{MONO}" font-size="13" letter-spacing="2" fill="{t["accent"]}">{num}</text>'
        f'<text x="40" y="36" font-family="{MONO}" font-size="13" letter-spacing="2" fill="{t["text"]}">{label}</text>'
        f'<line x1="{lw}" y1="31.5" x2="{W - 2}" y2="31.5" stroke="{t["faint"]}" stroke-width="1"/>'
    )
    return svg(W, H, body, label.title())


# ---------------------------------------------------------------------------
# Cards de projeto
# ---------------------------------------------------------------------------

def card_frame(theme, title, lines, tags, art):
    t = THEMES[theme]
    W, H = 600, 400
    p = [
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="14" fill="{t["panel"]}" stroke="{t["faint"]}"/>',
        f'<clipPath id="art"><rect x="16" y="16" width="{W - 32}" height="212" rx="9"/></clipPath>',
        f'<g clip-path="url(#art)">{art}</g>',
        f'<text x="28" y="272" font-family="{SANS}" font-size="22" font-weight="650" fill="{t["text"]}">{esc(title)}</text>',
    ]
    for i, ln in enumerate(lines):
        p.append(
            f'<text x="28" y="{302 + i * 21}" font-family="{SANS}" font-size="14.5" fill="{t["muted"]}">{esc(ln)}</text>'
        )
    x = 28
    for tag in tags:
        w = len(tag) * 7.2 + 18
        p.append(
            f'<rect x="{x}" y="356" width="{w}" height="24" rx="12" fill="{t["chip"]}" stroke="{t["faint"]}"/>'
            f'<text x="{x + w / 2}" y="372" text-anchor="middle" font-family="{MONO}" font-size="11.5" fill="{t["muted"]}">{tag}</text>'
        )
        x += w + 8
    return svg(W, H, "".join(p), title)


def orbit_art():
    """Mini Code Editor no tema Orbit Dark (igual nas duas versões)."""
    x0, y0, w, h = 16, 16, 568, 212
    p = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="#0b0f14"/>']
    # trilho de atividades
    p.append(f'<rect x="{x0}" y="{y0}" width="34" height="{h}" fill="#10161d"/>')
    for i in range(5):
        col = "#3fb950" if i == 0 else "#3a4450"
        p.append(f'<rect x="{x0 + 11}" y="{y0 + 16 + i * 26}" width="12" height="12" rx="3" fill="{col}"/>')
    # abas
    p.append(f'<rect x="{x0 + 34}" y="{y0}" width="250" height="26" fill="#10161d"/>')
    tabs = [("classificacao.js", True), ("mosaico.js", False)]
    tx = x0 + 34
    for name, active in tabs:
        tw = len(name) * 6.4 + 20
        if active:
            p.append(f'<rect x="{tx}" y="{y0}" width="{tw}" height="26" fill="#0b0f14"/>'
                     f'<rect x="{tx}" y="{y0}" width="{tw}" height="2" fill="#3fb950"/>')
        p.append(f'<text x="{tx + 10}" y="{y0 + 17}" font-family="{MONO}" font-size="10.5" '
                 f'fill="{"#e6edf3" if active else "#6b7682"}">{name}</text>')
        tx += tw
    # código
    code = [
        [("var ", "#ff7b72"), ("col", "#e6edf3"), (" = ", "#8b949e"), ("ee.Image", "#d2a8ff"), ("(asset);", "#e6edf3")],
        [("var ", "#ff7b72"), ("y2024", "#e6edf3"), (" = ", "#8b949e"), ("col.select", "#d2a8ff"), ("(", "#e6edf3"), ("'b2024'", "#a5d6ff"), (");", "#e6edf3")],
        [],
        [("Map", "#e6edf3"), (".addLayer", "#d2a8ff"), ("(y2024, vis, ", "#e6edf3"), ("'2024'", "#a5d6ff"), (");", "#e6edf3")],
        [("Map", "#e6edf3"), (".centerObject", "#d2a8ff"), ("(belem, ", "#e6edf3"), ("9", "#79c0ff"), (");", "#e6edf3")],
        [],
        [("// legend with class names", "#6b7682")],
        [("orbit", "#e6edf3"), (".legend", "#d2a8ff"), ("(", "#e6edf3"), ("'land cover'", "#a5d6ff"), (");", "#e6edf3")],
    ]
    cy = y0 + 46
    for i, toks in enumerate(code):
        p.append(f'<text x="{x0 + 44}" y="{cy + i * 19}" font-family="{MONO}" font-size="10.5" fill="#3a4450">{i + 1}</text>')
        if toks:
            spans = "".join(f'<tspan fill="{c}">{esc(s)}</tspan>' for s, c in toks)
            p.append(f'<text x="{x0 + 62}" y="{cy + i * 19}" font-family="{MONO}" font-size="10.5" xml:space="preserve">{spans}</text>')
    # cursor
    p.append(f'<rect x="{x0 + 62 + 30 * 6.3}" y="{cy + 7 * 19 - 10}" width="1.5" height="13" fill="#3fb950">'
             f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1.1s" repeatCount="indefinite"/></rect>')
    # mapa
    mx, my, mw = x0 + 300, y0, w - 300
    p.append(f'<rect x="{mx}" y="{my}" width="{mw}" height="{h}" fill="#0f1a14"/>')
    rnd = random.Random(3)
    cs = 12
    frames = landscape(23, 18, seed=11, river_col=17)[2]
    for r in range(18):
        for c in range(23):
            g = frames[(r, c)]
            p.append(f'<rect x="{mx + c * cs}" y="{my + r * cs}" width="{cs - 1}" height="{cs - 1}" fill="{CLASS_COLOR[g]}" opacity="0.92"/>')
    # painel de legenda
    lx, ly = mx + mw - 120, my + h - 104
    p.append(f'<rect x="{lx}" y="{ly}" width="108" height="92" rx="6" fill="#0b0f14" opacity="0.92" stroke="#26303a"/>')
    p.append(f'<text x="{lx + 10}" y="{ly + 17}" font-family="{MONO}" font-size="9.5" fill="#e6edf3">land cover</text>')
    for i, (cls, label) in enumerate(CLASS_LABEL[:4]):
        short = label.split()[0]
        p.append(f'<rect x="{lx + 10}" y="{ly + 27 + i * 15}" width="8" height="8" rx="2" fill="{CLASS_COLOR[cls]}"/>'
                 f'<text x="{lx + 24}" y="{ly + 34 + i * 15}" font-family="{MONO}" font-size="9" fill="#8b949e">{short}</text>')
    # controles de zoom
    p.append(f'<rect x="{mx + 10}" y="{my + 10}" width="22" height="44" rx="5" fill="#0b0f14" opacity="0.92" stroke="#26303a"/>'
             f'<text x="{mx + 21}" y="{my + 27}" text-anchor="middle" font-family="{MONO}" font-size="13" fill="#e6edf3">+</text>'
             f'<text x="{mx + 21}" y="{my + 48}" text-anchor="middle" font-family="{MONO}" font-size="13" fill="#e6edf3">−</text>')
    return "".join(p)


def trajectories_art(theme):
    """Oito trajetórias de Bilintoh et al. (2024) como séries de pixels anuais."""
    t = THEMES[theme]
    x0, y0, w, h = 16, 16, 568, 212
    bg = "#0b0f14" if theme == "dark" else "#f6f8fa"
    absent = "#1c232b" if theme == "dark" else "#e1e6eb"
    p = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="{bg}"/>']
    n = 40  # 1985–2024

    def series(kind):
        s = []
        for i in range(n):
            if kind == "stable_p":
                v = 1
            elif kind == "stable_a":
                v = 0
            elif kind == "loss":
                v = 1 if i < 17 else 0
            elif kind == "gain":
                v = 0 if i < 23 else 1
            elif kind == "loss_alt":
                v = 1 if i < 9 or 14 <= i < 20 else 0
            elif kind == "gain_alt":
                v = 1 if 12 <= i < 16 or i >= 27 else 0
            elif kind == "alt_loss":
                v = 1 if i < 7 or 12 <= i < 22 or 30 <= i < 34 else 0
            else:  # alt_gain
                v = 1 if 6 <= i < 13 or 21 <= i < 26 or i >= 33 else 0
            s.append(v)
        return s

    rows = [
        ("loss without alternation", "loss", "#d4271e"),
        ("loss with alternation", "loss_alt", "#e8743b"),
        ("gain without alternation", "gain", "#1f8d49"),
        ("gain with alternation", "gain_alt", "#7dc975"),
        ("all alternation, loss first", "alt_loss", "#c27ba0"),
        ("all alternation, gain first", "alt_gain", "#8f7cd6"),
        ("stable presence", "stable_p", "#4d8fe0"),
        ("stable absence", "stable_a", "#8b949e"),
    ]
    lab_w = 206
    cw = (w - lab_w - 28) / n
    for j, (label, kind, color) in enumerate(rows):
        ry = y0 + 22 + j * 22
        p.append(f'<rect x="{x0 + 14}" y="{ry - 8}" width="8" height="8" rx="2" fill="{color}"/>'
                 f'<text x="{x0 + 28}" y="{ry}" font-family="{MONO}" font-size="10" fill="{t["muted"]}">{label}</text>')
        for i, v in enumerate(series(kind)):
            cx = x0 + lab_w + i * cw
            fill = color if v else absent
            p.append(f'<rect x="{cx:.1f}" y="{ry - 11}" width="{cw - 2:.1f}" height="14" rx="2" fill="{fill}"/>')
    # eixo
    ay = y0 + h - 12
    p.append(f'<text x="{x0 + lab_w}" y="{ay}" font-family="{MONO}" font-size="10" fill="{t["muted"]}">1985</text>'
             f'<text x="{x0 + w - 14}" y="{ay}" text-anchor="end" font-family="{MONO}" font-size="10" fill="{t["muted"]}">2024</text>')
    # cursor de tempo
    top, bottom = y0 + 8, y0 + 22 + 7 * 22 + 6
    sx0, sx1 = x0 + lab_w - 1, x0 + lab_w + n * cw - 1
    p.append(f'<rect x="{sx0}" y="{top}" width="2" height="{bottom - top}" rx="1" fill="{t["text"]}" opacity="0.85">'
             f'<animate attributeName="x" values="{sx0};{sx1};{sx1}" keyTimes="0;0.85;1" dur="7s" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="0;0.85;0.85;0" keyTimes="0;0.06;0.85;1" dur="7s" repeatCount="indefinite"/></rect>')
    return "".join(p)


def stack(theme):
    t = THEMES[theme]
    groups = [
        ("REMOTE SENSING", ["Earth Engine", "Sentinel-2", "Landsat", "MapBiomas"]),
        ("CLOUD", ["Cloud Storage", "BigQuery", "Compute Engine", "COG", "STAC"]),
        ("LANGUAGES", ["Python", "TypeScript", "JavaScript", "SQL"]),
        ("WEB", ["NestJS", "React", "MapLibre", "PostgreSQL"]),
        ("3D &amp; LIDAR", ["PDAL", "COPC", "3D Tiles", "Potree", "Blender"]),
    ]
    W = 1200
    H = 30 + len(groups) * 46
    p = []
    for i, (label, items) in enumerate(groups):
        y = 20 + i * 46
        p.append(f'<text x="2" y="{y + 18}" font-family="{MONO}" font-size="12" letter-spacing="1.8" fill="{t["muted"]}">{label}</text>')
        x = 200
        for it in items:
            w = len(it) * 8.3 + 28
            p.append(
                f'<rect x="{x}" y="{y}" width="{w}" height="28" rx="14" fill="{t["chip"]}" stroke="{t["faint"]}"/>'
                f'<text x="{x + w / 2}" y="{y + 18.5}" text-anchor="middle" font-family="{SANS}" font-size="14" fill="{t["text"]}">{it}</text>'
            )
            x += w + 10
    return svg(W, H, "".join(p), "Toolkit")


def footer(theme):
    t = THEMES[theme]
    W, H = 1200, 120
    # rio: curvas que escoam lentamente
    waves = []
    for i, (amp, op, dur) in enumerate([(6, 0.9, 9), (4, 0.5, 13), (3, 0.3, 17)]):
        y = 40 + i * 12
        pts = " ".join(
            f"{'M' if x == -400 else 'L'}{x},{y + amp * math.sin(x / 70 + i)}" for x in range(-400, W + 401, 10)
        )
        waves.append(
            f'<path d="{pts}" fill="none" stroke="{CLASS_COLOR[WATER]}" stroke-width="1.6" stroke-opacity="{op}">'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;{-140 * math.pi} 0" '
            f'dur="{dur}s" repeatCount="indefinite"/></path>'
        )
    body = (
        f'<clipPath id="fc"><rect x="0" y="0" width="{W}" height="80"/></clipPath>'
        f'<g clip-path="url(#fc)">{"".join(waves)}</g>'
        f'<text x="{W / 2}" y="108" text-anchor="middle" font-family="{MONO}" font-size="12" letter-spacing="1.8" '
        f'fill="{t["muted"]}">BELÉM DO PARÁ, ONDE O GUAMÁ ENCONTRA A BAÍA DO GUAJARÁ</text>'
    )
    return svg(W, H, body, "Belém, Pará")


def main():
    OUT.mkdir(exist_ok=True)
    for theme in THEMES:
        files = {
            "header": header(theme),
            "section-featured": divider(theme, "01", "FEATURED"),
            "section-toolkit": divider(theme, "02", "TOOLKIT"),
            "section-github": divider(theme, "03", "ON GITHUB"),
            "card-orbit": card_frame(
                theme,
                "Orbit for Earth Engine",
                [
                    "Turns the Earth Engine Code Editor into a modern workspace:",
                    "themes, tabs, legends, measuring tools, charts and tasks.",
                ],
                ["userscript", "javascript", "earth engine"],
                orbit_art(),
            ),
            "card-trajectories": card_frame(
                theme,
                "Land use trajectories in Brazil",
                [
                    "Four decades of land change, pixel by pixel, with MapBiomas",
                    "Collection 10. Code and dashboard for the paper.",
                ],
                ["earth engine", "python", "1985–2024"],
                trajectories_art(theme),
            ),
            "stack": stack(theme),
            "footer": footer(theme),
        }
        for name, content in files.items():
            (OUT / f"{name}-{theme}.svg").write_text(content, encoding="utf-8")
    print("ok:", sorted(p.name for p in OUT.glob("*.svg")))


if __name__ == "__main__":
    main()
