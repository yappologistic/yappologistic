"""Builds the static profile SVGs: hero, buttons, section headings, toolbox, footer.

Run after editing: python scripts/build_assets.py   (needs fonttools, brotli, pillow)
The live cards (projects, stats) are built daily by scripts/refresh.py.
"""
from __future__ import annotations

import math

import art
from common import BONE, NARROW_CSS, THEMES, diamond, esc, measure, style, svg, text, write

W = 828


def ground(c: dict, x: float, y: float, w: float, h: float) -> str:
    return art.image(art.ground(w, h, *c["marble"], c["stone"]), x, y, w, h, 90)


# ------------------------------------------------------------------------ hero

def wave(level: float, high: float, period: float, wide: float, deep: float) -> str:
    """A surface that repeats, so that it can run on for ever, and all that is under it."""
    steps = int((wide + period) / 6)
    line = " ".join(f"{i * 6} {level + high * math.sin(i * 6 / period * math.tau):.1f}" for i in range(steps + 1))
    return f"M{line}V{deep}H0z"


def orb(c: dict, x: float, y: float, size: float) -> tuple[str, str, str]:
    """The heart of the app: a glass in its setting, half full of blood that sways. Its rules, its
    definitions and its picture."""
    k = size / 600
    cx, cy, r = x + 299.5 * k, y + 299.5 * k, 187 * k
    left, top = cx - r, cy - r
    level = 2 * r * 0.40
    back = wave(level - 6, 5, r * 2, r * 2, 2 * r)
    front = wave(level + 12, 5, r * 2, r * 2, 2 * r)
    sway = (f".sway{{animation:sway 7s linear infinite;}}.slow{{animation-duration:11s;animation-direction:reverse;}}"
            f"@keyframes sway{{to{{transform:translateX({-2 * r:.1f}px);}}}}"
            f".glow{{animation:glow 4.6s ease-in-out infinite alternate;}}@keyframes glow{{0%{{opacity:.15;}}to{{opacity:.75;}}}}")
    blood = art.uri(art.piece("orb-blood"), 84)
    return sway, f"""<radialGradient id="glass" cx=".5" cy=".3" r=".75"><stop stop-color="{c['glass'][0]}"/><stop offset="1" stop-color="{c['glass'][1]}"/></radialGradient>
<linearGradient id="skin" gradientUnits="userSpaceOnUse" x2="0" y1="{level - 8:.1f}" y2="{level + 20:.1f}"><stop stop-color="#140102"/><stop offset="1" stop-color="#b3151a"/></linearGradient>
<radialGradient id="lamp" cx=".5" cy=".78" r=".5"><stop stop-color="#ff3a24" stop-opacity=".55"/><stop offset="1" stop-color="#ff2a18" stop-opacity="0"/></radialGradient>
<clipPath id="ball"><circle cx="{r:.1f}" cy="{r:.1f}" r="{r:.1f}"/></clipPath>
<clipPath id="tide"><path class="sway" d="{front}"/></clipPath>""", f"""
<g transform="translate({left:.1f} {top:.1f})"><g clip-path="url(#ball)">
<rect width="{2 * r:.1f}" height="{2 * r:.1f}" fill="url(#glass)"/>
<path class="sway slow" d="{back}" fill="url(#skin)"/>
<g clip-path="url(#tide)"><image width="{2 * r:.1f}" height="{2 * r:.1f}" href="{blood}"/><rect class="glow" width="{2 * r:.1f}" height="{2 * r:.1f}" fill="url(#lamp)"/></g>
<path class="sway" d="{front}" fill="none" stroke="#e8402c" stroke-opacity=".7"/>
</g></g>
{art.image(art.points(art.piece('orb-light'), 480 * k, 480 * k), x + 60 * k, y + 60 * k, 480 * k, 480 * k)}
{art.image(art.points(art.piece('orb-setting'), size, size), x, y, size, size, 84)}"""


def hero(t: str) -> str:
    c = THEMES[t]
    H, x0 = 392, 54
    name, l1, l2 = "yappologistic", "Native apps for", "Linux and Windows."
    lede = ["Music players, file managers, desktop shells", "and UI toolkits. Open source, with spring motion",
            "and full keyboard support."]
    cmd = "gh repo list yappologistic --source"
    side = 316
    css, defs, heart = orb(c, W - side - 34, 52, side)
    cw = measure("sans", "$ " + cmd, 15) + 36
    body = f"""<defs>{style({'black': name + l1 + l2, 'sans': ''.join(lede) + '$ ' + cmd}, css + NARROW_CSS)}
{defs}</defs>
{ground(c, 8, 28, W - 16, H - 36)}
{heart}
{art.image(art.window(W, H), 0, 0, W, H, 82)}
{text('black', name, W / 2, 35, 20, BONE, 'middle')}
<g class="w">
{text('black', l1, x0, 126, 50, c['title'], delay=.05)}
{text('black', l2, x0, 176, 50, c['title'], delay=.12)}
{''.join(text('sans', s, x0, 218 + i * 24, 17.5, c['soft'], delay=.2 + i * .05) for i, s in enumerate(lede))}
<g class="rise" style="animation-delay:.38s">
{art.image(art.around('kit-well', cw, 40, (28, 28)), x0 - 2, 296, cw, 40)}
<text x="{x0 + 16}" y="321.5" class="sans" font-size="15" fill="#93867a">$ <tspan fill="#efded0">{esc(cmd)}</tspan></text>
</g></g>
<g class="n">
{text('black', l1, x0 - 14, 190, 57, c['title'])}
{text('black', l2, x0 - 14, 254, 57, c['title'])}
</g>"""
    return svg(W, H, f"{name}. {l1} {l2} {' '.join(lede)}", body)


# --------------------------------------------------------------------- buttons

def button(label: str, primary: bool) -> str:
    size, h = 17, 46
    w = round(measure("serif", label, size) + 76)
    body = f"""<defs>{style({'serif': label})}</defs>
{art.image(art.plate(w, h, primary), 0, 0, w, h, 84)}
{text('serif', label, w / 2, h / 2 + 5.5, size, BONE, 'middle')}"""
    return svg(w, h, label, body)


# --------------------------------------------------------------------- headings

HEADINGS = [
    ("featured", "Featured projects", "The newest one, and the six that people use most."),
    ("more", "More from the workshop", "Desktop utilities, developer tools and learning material."),
    ("toolbox", "Toolbox", "What these are built with."),
    ("activity", "Activity", "Refreshed every day by a GitHub Action."),
]


def rule(c: dict, half: float, y: float, k: float) -> str:
    """A hairline from each side that ends in a thorn before the words."""
    end = f'<image width="34" height="14" href="{art.uri(art.piece("line-end"), 90)}"/>'
    one = (f'<g transform="translate({W / 2 - half - 34 * k:.1f} {y - 7 * k:.1f}) scale({k})">{end}'
           f'<path d="M-{170 / k:.0f} 7H2" stroke="url(#fade)"/></g>')
    return (f'<linearGradient id="fade" gradientUnits="userSpaceOnUse" x1="-{170 / k:.0f}" x2="0">'
            f'<stop stop-color="{c["line"]}" stop-opacity="0"/><stop offset="1" stop-color="{c["line"]}"/></linearGradient>'
            f'{one}<g transform="matrix(-1 0 0 1 {W} 0)">{one}</g>')


def heading(t: str, title: str, lede: str) -> str:
    c = THEMES[t]
    H, size, big = 92, 36, 66
    body = f"""<defs>{style({'black': title, 'sans': lede}, NARROW_CSS)}</defs>
<g class="w">{rule(c, measure('black', title, size) / 2 + 18, 36, 1)}
{text('black', title, W / 2, 47, size, c['title'], 'middle')}
{text('sans', lede, W / 2, 78, 17, c['soft'], 'middle')}</g>
<g class="n">{text('black', title, W / 2, 66, big, c['title'], 'middle')}</g>"""
    return svg(W, H, f"{title}. {lede}", body)


# ---------------------------------------------------------------------- toolbox

TOOLBOX = [
    ("languages", "Languages", ["C++23", "C99", "Rust", "C#", "TypeScript", "Python", "Blood"]),
    ("frameworks", "Frameworks", ["Qt 6", "QML / Qt Quick", "egui", "WPF / .NET", "Win32", "Direct3D 11", "Rune"]),
    ("systems", "Systems", ["Linux", "Wayland", "Hyprland", "Windows 11", "Material 3", "Noctalia"]),
]


def toolbox(t: str, title: str, items: list[str]) -> str:
    c = THEMES[t]
    w, h, top = 272, 218, 14
    rows = "".join(
        diamond(33 + i % 2 * 106, 92 + i // 2 * 30 - 5, 3.2, c["blood"])
        + text("sans", s, 44 + i % 2 * 106, 92 + i // 2 * 30, 16, c["ink"])
        for i, s in enumerate(items))
    body = f"""<defs>{style({'caps': title, 'sans': ''.join(items)})}</defs>
<rect x="12" y="{top + 12}" width="{w - 24}" height="{h - top - 25}" fill="{c['slab']}"/>
{art.image(art.panel(w, h - top), 0, top, w, h - top)}
{art.image(art.piece('panel-crest'), w / 2 - 40, top - 13, 80, 36, 84)}
{text('caps', title, w / 2, 57, 17, c['soft'], 'middle')}
{rows}"""
    return svg(w, h, f"{title}: {', '.join(items)}", body)


# ----------------------------------------------------------------------- footer

def footer(t: str) -> str:
    c = THEMES[t]
    H, size = 312, 452
    title = "Thanks for stopping by."
    tracery, panes = art.rose(size, ("#2c0305", "#a90e10", "#ff7a66"))
    foot = H - 14
    x, y = (W - size) / 2, foot - size / 2
    # The panes lie between the eye of the window and its rim.
    eye, rim = size * 48 / 340, size * 135 / 340
    wake = (".wake{animation:wake 5s ease-in-out infinite alternate;}@keyframes wake{0%{opacity:.55;}to{opacity:1;}}")
    body = f"""<defs>{style({'black': title}, wake + NARROW_CSS)}
<radialGradient id="halo" gradientUnits="userSpaceOnUse" cx="{W / 2}" cy="{H}" r="400"><stop stop-color="#e02a1c" stop-opacity="{c['halo']}"/><stop offset="1" stop-color="#e02a1c" stop-opacity="0"/></radialGradient></defs>
{ground(c, 12, 12, W - 24, H - 25)}
<rect class="wake" x="12" y="12" width="{W - 24}" height="{H - 25}" fill="url(#halo)"/>
<path d="M{W / 2 - rim:.1f} {foot}a{rim:.1f} {rim:.1f} 0 0 1 {2 * rim:.1f} 0h{eye - rim:.1f}a{eye:.1f} {eye:.1f} 0 0 0-{2 * eye:.1f} 0z" fill="#1c0304"/>
<g class="wake">{art.image(panes, x, y, size, size / 2, 78)}</g>
{art.image(tracery, x, y, size, size / 2, 78)}
{art.image(art.panel(W, H), 0, 0, W, H)}
<g class="w">{text('black', title, W / 2, 56, 34, c['title'], 'middle')}</g>
<g class="n">{text('black', title, W / 2, 62, 52, c['title'], 'middle')}</g>"""
    return svg(W, H, title, body)


def main() -> None:
    write("btn-projects.svg", button("Browse projects", True))
    write("btn-coffee.svg", button("Buy me a coffee", False))
    for t in THEMES:
        write(f"hero-{t}.svg", hero(t))
        for slug, title, lede in HEADINGS:
            write(f"h-{slug}-{t}.svg", heading(t, title, lede))
        for slug, title, items in TOOLBOX:
            write(f"toolbox-{slug}-{t}.svg", toolbox(t, title, items))
        write(f"footer-{t}.svg", footer(t))
    print("built static assets")


if __name__ == "__main__":
    main()
