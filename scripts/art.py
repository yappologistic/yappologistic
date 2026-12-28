"""The sculpted pieces of BloodLust, put together at the size a picture needs.

Every piece is drawn at two pixels for one point, and so is every picture made from them.
"""
from __future__ import annotations

import base64
import io
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageOps

ART = Path(__file__).resolve().parent.parent / "assets" / "art"
S = 2


@lru_cache(maxsize=None)
def piece(name: str) -> Image.Image:
    return Image.open(ART / f"{name}.png").convert("RGBA")


def points(im: Image.Image, w: float, h: float) -> Image.Image:
    return im.resize((round(w * S), round(h * S)), Image.LANCZOS)


def sheet(w: float, h: float) -> Image.Image:
    return Image.new("RGBA", (round(w * S), round(h * S)))


def lay(on: Image.Image, im: Image.Image, x: float, y: float) -> None:
    on.alpha_composite(im, (round(x * S), round(y * S)))


def beside(one: Image.Image, two: Image.Image, at: tuple[int, int]) -> Image.Image:
    out = Image.new("RGBA", (at[0] + two.width, at[1] + two.height))
    out.paste(one)
    out.paste(two, at)
    return out


def tiled(im: Image.Image, w: int, h: int) -> Image.Image:
    """`im` again and again, every other one mirrored, so that no seam shows."""
    if w > im.width:
        im = beside(im, ImageOps.mirror(im), (im.width, 0))
    if h > im.height:
        im = beside(im, ImageOps.flip(im), (0, im.height))
    out = Image.new("RGBA", (w, h))
    for y in range(0, h, im.height):
        for x in range(0, w, im.width):
            out.paste(im, (x, y))
    return out


def around(name: str, w: float, h: float, corner: tuple[int, int]) -> Image.Image:
    """A frame of any size: its corners stay, its sides repeat, its middle is stretched."""
    im, (cx, cy) = piece(name), corner
    w, h = round(w * S), round(h * S)
    iw, ih = im.size
    out = Image.new("RGBA", (w, h))
    middle = im.crop((cx, cy, iw - cx, ih - cy))
    out.paste(middle.resize((w - 2 * cx, h - 2 * cy), Image.LANCZOS), (cx, cy))
    if ih > 2 * cy:
        out.paste(tiled(im.crop((0, cy, cx, ih - cy)), cx, h - 2 * cy), (0, cy))
        out.paste(tiled(im.crop((iw - cx, cy, iw, ih - cy)), cx, h - 2 * cy), (w - cx, cy))
    out.paste(tiled(im.crop((cx, 0, iw - cx, cy)), w - 2 * cx, cy), (cx, 0))
    out.paste(tiled(im.crop((cx, ih - cy, iw - cx, ih)), w - 2 * cx, cy), (cx, h - cy))
    for x, sx in ((0, 0), (w - cx, iw - cx)):
        for y, sy in ((0, 0), (h - cy, ih - cy)):
            out.paste(im.crop((sx, sy, sx + cx, sy + cy)), (x, y))
    return out


def window(w: float, h: float) -> Image.Image:
    """The frame of the app's window: beam, crest, corners, sides and a thin foot."""
    out = sheet(w, h)
    beam = piece("frame-beam")
    half = tiled(beam, out.width // 2, beam.height)
    out.alpha_composite(ImageOps.mirror(half), (0, 13 * S))
    out.alpha_composite(half, (out.width - half.width, 13 * S))
    for name, x in (("frame-side-left", 3), ("frame-side-right", w - 13)):
        side = piece(name)
        lay(out, tiled(side, side.width, round((h - 42) * S)), x, 28)
    foot = piece("frame-foot")
    lay(out, tiled(foot, round((w - 28) * S), foot.height), 14, h - 11)
    lay(out, piece("frame-top-left"), 0, 0)
    lay(out, piece("frame-top-right"), w - 74, 0)
    lay(out, piece("frame-bottom-left"), 0, h - 50)
    lay(out, piece("frame-bottom-right"), w - 50, h - 50)
    lay(out, piece("frame-crest"), (w - 268) / 2, 0)
    return out


def panel(w: float, h: float) -> Image.Image:
    return around("panel-side", w, h, (92, 92))


def plate(w: float, h: float, lit: bool) -> Image.Image:
    """The main button of the app, or its quieter sister, in its iron holder."""
    out = points(piece("kit-enamel" if lit else "kit-lacquer"), w, h)
    out.alpha_composite(around("kit-holder", w, h, (56, 43)))
    return out


def blade(w: float, scale: float) -> tuple[Image.Image, Image.Image, tuple[float, float]]:
    """A blade without its blood, in two layers for the blood to run between, and where it runs."""
    h = 64 * scale
    mouth, point = 77 * scale, 46 * scale
    start, end = 52 * scale, w - point

    def at(name: str, pw: float, ph: float) -> Image.Image:
        return points(piece(name), pw * scale, ph * scale)

    under, over = sheet(w, h), sheet(w, h)

    def along(on: Image.Image, im: Image.Image) -> None:
        run = tiled(im, round((end - start) * S), im.height)
        on.alpha_composite(run, (round(start * S), (on.height - im.height) // 2))

    lay(under, at("blade-glass", 32, 32), 17 * scale, 16 * scale)
    along(under, at("blade-empty", 400, 11))
    along(over, at("blade-rail", 200, 15))
    clasp = at("blade-clasp", 8, 22)
    for quarter in (1, 2, 3):
        lay(over, clasp, mouth + (end - mouth) * quarter / 4 - 4 * scale, 21 * scale)
    lay(over, at("blade-tip", 52, 28), w - 52 * scale, 18 * scale)
    lay(over, at("blade-hilt-0", 96, 64), 0, 0)
    return under, over, (mouth, end)


def ground(w: float, h: float, deep: str, light: str, name: str) -> Image.Image:
    """The stone or the parchment behind everything, in the two colours of the theme."""
    im = ImageOps.fit(piece(name).convert("L"), (round(w), round(h)), Image.LANCZOS)
    return ImageOps.colorize(im, deep, light)


def rose(size: float, blood: tuple[str, str, str]) -> tuple[Image.Image, Image.Image]:
    """The upper half of the rose window: its tracery, and its panes full of blood."""
    stones, whole = piece("rose-stones"), sheet(size, size)
    lit = ImageOps.colorize(ImageOps.autocontrast(stones.convert("L"), cutoff=(1, 0.2)), *blood[::2], mid=blood[1])
    lit.putalpha(stones.getchannel("A"))
    side = size * 720 / 820
    lay(whole, points(lit, side, side), (size - side) / 2, (size - side) / 2)
    half = (0, 0, whole.width, whole.height // 2)
    return points(piece("rose-tracery"), size, size).crop(half), whole.crop(half)


def uri(im: Image.Image, quality: int = 80) -> str:
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=quality, alpha_quality=85, method=6)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def image(im: Image.Image, x: float, y: float, w: float, h: float, quality: int = 80, more: str = "") -> str:
    return f'<image x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" href="{uri(im, quality)}" {more}/>'
