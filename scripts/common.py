"""Shared pieces for the profile SVGs.

The look is that of BloodLust: its frame of dark bronze, its letters and two of its themes.
A dark page gets Sanguine, a light page gets Daywalker. Blood is only for what is alive.
"""
from __future__ import annotations

import base64
import io
from functools import lru_cache
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
OUT = ROOT / "assets"

THEMES = {
    "dark": {
        "stone": "ground-marble", "marble": ("#040405", "#363638"),
        "slab": "#131214",
        "title": "#f6e8d6", "ink": "#efded0", "soft": "#b8a998", "faint": "#93867a",
        "hair": "#2b231f", "line": "#574a3f", "blood": "#d41a16", "glass": ("#17100f", "#050304"), "halo": .42,
    },
    "light": {
        "stone": "ground-parchment", "marble": ("#6e5836", "#f7efde"),
        "slab": "#f2ead8",
        "title": "#1b100d", "ink": "#241814", "soft": "#56463d", "faint": "#625146",
        "hair": "#cdbfa2", "line": "#918069", "blood": "#9e0f1b", "glass": ("#eae0c9", "#c9bb9b"), "halo": .22,
    },
}
# What is written on enamel, on iron and on a picture is bone on every page.
BONE = "#fcf3e2"

FONT_FILES = {
    "black": "GrenzeGotisch-Medium.woff2",
    "serif": "Alegreya-SemiBold.woff2",
    "sans": "AlegreyaSans-Regular.woff2",
    "caps": "AlegreyaSans-SmallCaps.woff2",
}

EASE = "cubic-bezier(.22,1,.36,1)"

# A picture that is shown narrow, as on a phone, shows its `.n` parts in place of its `.w` parts.
BASE_CSS = f"""
.black{{font-family:'BBlack',serif;}}
.serif{{font-family:'BSerif',serif;}}
.sans{{font-family:'BSans',sans-serif;}}
.caps{{font-family:'BCaps',sans-serif;letter-spacing:.075em;}}
.n{{display:none;}}
.rise{{animation:rise 720ms {EASE} both;}}
@keyframes rise{{0%{{opacity:0;transform:translateY(10px);}}}}
.flow{{animation:flow 1600ms {EASE} both;}}
@keyframes flow{{0%{{transform:translateX(var(--dry));}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important;}}}}
"""
NARROW_CSS = "@media (max-width:560px){.n{display:inline;}.w{display:none;}}"


@lru_cache(maxsize=None)
def _font(key: str) -> TTFont:
    return TTFont(FONTS / FONT_FILES[key])


def measure(key: str, text: str, size: float) -> float:
    f = _font(key)
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    w = sum(hmtx[cmap.get(ord(ch), cmap[ord("?")])][0] for ch in text) * size / upm
    return w + (0.075 * size * len(text) if key == "caps" else 0)


def wrap(key: str, text: str, size: float, width: float) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if measure(key, trial, size) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


FAMILY = {"black": "BBlack", "serif": "BSerif", "sans": "BSans", "caps": "BCaps"}


def font_faces(used: dict[str, str]) -> str:
    """@font-face rules, each font subset to only the characters used."""
    rules = []
    for key, text in used.items():
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["kern", "liga", "calt"]
        opts.name_IDs = []
        opts.notdef_outline = False
        font = TTFont(FONTS / FONT_FILES[key])
        sub = subset.Subsetter(options=opts)
        sub.populate(text="".join(sorted(set(text + " "))))
        sub.subset(font)
        buf = io.BytesIO()
        font.flavor = "woff2"
        font.save(buf)
        b64 = base64.b64encode(buf.getvalue()).decode()
        rules.append(f"@font-face{{font-family:'{FAMILY[key]}';src:url(data:font/woff2;base64,{b64}) format('woff2');}}")
    return "\n".join(rules)


def style(used: dict[str, str], extra: str = "") -> str:
    return f"<style>\n{font_faces(used)}\n{BASE_CSS}\n{extra}\n</style>"


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def text(kind: str, words: str, x: float, y: float, size: float, fill: str,
         anchor: str = "start", delay: float | None = None) -> str:
    """One line. With a `delay` it rises into its place after that many seconds."""
    rise = "" if delay is None else f' style="animation-delay:{delay:.2f}s"'
    names = f"{kind}{'' if delay is None else ' rise'}"
    # The air after the last small capital would push a line that ends at the right.
    x += 0.075 * size * {"start": 0, "middle": 0.5, "end": 1}[anchor] if kind == "caps" else 0
    return (f'<text x="{x:.1f}" y="{y:.1f}" class="{names}"{rise} font-size="{size:g}" '
            f'text-anchor="{anchor}" fill="{fill}">{esc(words)}</text>')


def diamond(x: float, y: float, r: float, fill: str) -> str:
    return f'<path d="M{x:.1f} {y - r:.1f}l{r} {r}l-{r} {r}l-{r}-{r}z" fill="{fill}"/>'


def svg(w: float, h: float, label: str, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" width="{w:g}" height="{h:g}" '
            f'role="img" aria-label="{esc(label)}">\n{body}\n</svg>\n')


def write(name: str, content: str, out: Path = OUT) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / name).write_text(content, encoding="utf-8")
