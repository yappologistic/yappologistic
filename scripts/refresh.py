"""Builds the live profile cards from GitHub data. Run daily by .github/workflows/profile.yml.

Writes to $DIST (default ./dist):
  newest-<theme>.svg        the wide card of the newest project
  card-<repo>-<theme>.svg   featured cards with screenshot and live stars
  mini-<repo>-<theme>.svg   compact cards for the rest
  stats-<theme>.svg         stars, contributions, followers, projects
  languages-<theme>.svg     how much is written in what, as blades
Env: GITHUB_TOKEN, GH_USER (default yappologistic)
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import sys
import urllib.request
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import art  # noqa: E402
from common import BONE, NARROW_CSS, THEMES, diamond, measure, style, svg, text, wrap, write  # noqa: E402

USER = os.environ.get("GH_USER", "yappologistic")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
RAW = f"https://raw.githubusercontent.com/{USER}"
DIST = Path(os.environ.get("DIST", Path(__file__).resolve().parent.parent / "dist"))

NEWEST = ("BloodLust", "main", "assets/hero.png", 0,
          "A vampire of a download manager. Up to 32 connections per file, queues with schedules, and it picks up "
          "where it stopped.", ["Blood", "Rust", "Rune", "Linux", "Windows", "macOS"])

FEATURED = [
    ("Spun", "main", "assets/screenshots/spun-vinyl.png", .30,
     "A music player that spins your album art on a CD, vinyl, cassette or recorder.", ["C++", "Qt Quick", "Linux"]),
    ("Sung", "main", "packaging/pictures/artist.png", .0,
     "A player for YouTube Music, local files and your music server.", ["Rust", "Rune", "Linux"]),
    ("CUI", "master", "docs/images/showcase/dashboard-dark.png", .0,
     "Native UI components for C. About 150 of them, one C99 codebase, ~250 KB.", ["C99", "Win", "macOS", "Linux"]),
    ("Maia", "main", "docs/images/home.webp", .0,
     "A keyboard-first file manager. One GPU-drawn binary, with git beside your files.", ["Rust", "Rune", "Linux"]),
    ("Cohort", "main", "assets/screenshots/cohort.webp", .40,
     "Power, battery, fan curve and keyboard settings for Lenovo Legion laptops.", ["C++", "Qt Quick", "Linux"]),
    ("Ava", "main", "docs/ava-hero.png", (.2, 0, .8, .5),
     "A live-activity island for Windows 11, with optional Dwindle tiling.", ["C++20", "Qt Quick", "Win32"]),
]

MORE = [
    ("Nala", "A desktop companion for Hyprland that follows your cursor and changes shape.", ["C++", "Qt Quick"]),
    ("Orbit", "A rotary app launcher for Hyprland. Your favourites, a turn away.", ["C++", "Qt Quick"]),
    ("Wineel", "A radial Alt+Tab replacement for Windows 10 and 11.", ["C#", "WPF"]),
    ("winotch", "A notch overlay for Windows: media, notifications, agenda, system health.", ["C#", "WPF"]),
    ("FACT3", "A desktop control surface for coding agents like Claude Code and Codex.", ["TypeScript", "Electron"]),
    ("Sprinkle-CLI", "A multi-provider AI coding agent for the terminal.", ["Rust", "TUI"]),
    ("focus-friendly", "A Codex plugin that makes dense information easier to follow.", ["Python", "Codex"]),
    ("Unmuze", "A local desktop app for saving permitted YouTube and SoundCloud media.", ["Rust", "Rune"]),
    ("e-gurl-community-cpp-qt-qml-roadmap", "A free zero-to-capstone roadmap for modern C++23, Qt 6 and QML.", ["Learning"]),
    ("CSharp-Tutor", "Codex skills that teach and review C#, backed by the official docs.", ["C#", "Codex"]),
]
DISPLAY_NAME = {"winotch": "Winotch", "e-gurl-community-cpp-qt-qml-roadmap": "C++ / Qt roadmap",
                "CSharp-Tutor": "C# Tutor", "FACT3": "FACT3 Code", "Sprinkle-CLI": "Sprinkle CLI"}

# Large rebranded forks would drown out the code written here, and markup isn't a language you write apps in.
LANG_SKIP_REPOS = {"FACT3", "Sprinkle-CLI", "ZethCode", "scaling-spork-multiplatform"}
LANG_SKIP = {"MDX", "HTML", "CSS", "SCSS", "Makefile", "Dockerfile", "Shell", "PowerShell", "Batchfile", "Nix", "Inno Setup"}


def api(url: str, body: dict | None = None):
    req = urllib.request.Request(
        url if url.startswith("http") else f"https://api.github.com{url}",
        data=json.dumps(body).encode() if body else None,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-refresh",
                 **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "profile-refresh"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def collect() -> dict:
    user = api(f"/users/{USER}")
    repos, page = [], 1
    while True:
        batch = api(f"/users/{USER}/repos?per_page=100&page={page}&type=owner")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    own = [r for r in repos if not r["fork"] and not r["archived"] and r["name"] != USER]
    langs: dict[str, int] = {}
    for r in own:
        if r["name"] in LANG_SKIP_REPOS:
            continue
        for k, v in api(f"/repos/{USER}/{r['name']}/languages").items():
            if k not in LANG_SKIP:
                langs[k] = langs.get(k, 0) + v
    contrib = None
    if TOKEN:
        q = {"query": f'{{user(login:"{USER}"){{contributionsCollection{{contributionCalendar{{totalContributions}}}}}}}}'}
        contrib = api("https://api.github.com/graphql", q)["data"]["user"]["contributionsCollection"][
            "contributionCalendar"]["totalContributions"]
    return {"stars": {r["name"]: r["stargazers_count"] for r in own},
            "total_stars": sum(r["stargazers_count"] for r in own),
            "followers": user["followers"], "repos": len(own), "contrib": contrib, "langs": langs}


def fmt(n: int | None) -> str:
    if n is None:
        return "—"
    return f"{n / 1000:.1f}k".replace(".0k", "k") if n >= 1000 else str(n)


def cover(data: bytes, w: int, h: int, focus_y) -> Image.Image:
    """Crop-to-fill. focus_y is a vertical anchor (0 top, 1 bottom) or a crop box in fractions."""
    im = Image.open(io.BytesIO(data)).convert("RGB")
    if isinstance(focus_y, tuple):
        a, b, c2, d2 = focus_y
        im = im.crop((int(a * im.width), int(b * im.height), int(c2 * im.width), int(d2 * im.height)))
        focus_y = 0.0
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    left = (im.width - w) // 2
    top = int((im.height - h) * focus_y)
    return im.crop((left, top, left + w, top + h))


def stars(c: dict, n: int, right: float, y: float) -> str:
    x = right - measure("sans", fmt(n), 16)
    return (f'<path transform="translate({x - 19:.1f} {y - 12:.1f})" d="{ICONS["star"]}" fill="{c["blood"]}"/>'
            + text("sans", fmt(n), right, y, 16, c["ink"], "end"))


def tags(c: dict, words: list[str], x: float, y: float, width: float) -> str:
    """Words with a small cut stone between them, on as many lines as they need."""
    out, cx = [], x
    for word in words:
        w = measure("sans", word, 15)
        if cx > x and cx + w > x + width:
            cx, y = x, y + 22
        elif cx > x:
            out.append(diamond(cx - 9, y - 4.5, 2.6, c["blood"]))
        out.append(text("sans", word, cx, y, 15, c["faint"]))
        cx += w + 18
    return "".join(out)


def panel(c: dict, w: float, h: float) -> str:
    return (f'<rect x="12" y="12" width="{w - 24}" height="{h - 25}" fill="{c["slab"]}"/>'
            + art.image(art.panel(w, h), 0, 0, w, h))


def newest(t: str, name: str, img: Image.Image, desc: str, words: list[str], n: int) -> str:
    c = THEMES[t]
    W, H, ih = 828, 326, 290
    iw, x = round(ih * img.width / img.height), 560
    lines = wrap("sans", desc, 17, W - x - 28)
    under, over, (start, end) = art.blade(W - x - 26, .62)
    bw, bh, by = W - x - 26, 64 * .62, H - 70
    used = {"black": name, "sans": desc + "".join(words) + fmt(n)}
    body = f"""<defs>{style(used, NARROW_CSS)}
<clipPath id="i"><rect x="18" y="18" width="{iw}" height="{ih}"/></clipPath>
<clipPath id="b"><rect x="{start:.1f}" y="0" width="{end - start:.1f}" height="{bh}"/></clipPath>
<linearGradient id="dusk" x2="0" y2="1"><stop offset=".25" stop-color="#050304" stop-opacity="0"/><stop offset=".8" stop-color="#050304" stop-opacity=".94"/></linearGradient></defs>
<rect x="12" y="12" width="{W - 24}" height="{H - 25}" fill="{c['slab']}"/>
<g class="w">
<g clip-path="url(#i)">{art.image(img, 18, 18, iw, ih, 80, 'id="shot"')}</g>
<rect x="18.5" y="18.5" width="{iw - 1}" height="{ih - 1}" fill="none" stroke="{c['line']}"/>
{text('black', name, x, 66, 38, c['title'])}
{stars(c, n, W - 28, 63)}
{''.join(text('sans', s, x, 98 + i * 23, 17, c['soft']) for i, s in enumerate(lines))}
{tags(c, words, x, 98 + len(lines) * 23 + 14, W - x - 28)}
<g transform="translate({x - 2} {by})">{art.image(under, 0, 0, bw, bh, 84)}
<g clip-path="url(#b)"><g class="flow" style="--dry:-{end - start:.0f}px">{blood(start, end - start, bh, .62)}</g></g>
{art.image(over, 0, 0, bw, bh, 84)}</g>
</g>
<g class="n"><svg x="18" y="18" width="{W - 36}" height="{ih}"><use href="#shot" transform="translate(-28 -28) scale(1.56)"/></svg>
<rect x="18" y="18" width="{W - 36}" height="{ih}" fill="url(#dusk)"/>
{text('black', name, 50, 276, 82, BONE)}</g>
{art.image(art.panel(W, H), 0, 0, W, H)}"""
    return svg(W, H, f"{name}: {desc} {fmt(n)} stars", body)


def blood(x: float, w: float, h: float, scale: float) -> str:
    """The blood in a blade, with its leaning, brighter front."""
    top, high = h / 2 - 5.5 * scale, 11 * scale
    return (art.image(art.points(art.piece("blade-blood"), 400 * scale, high), x + w - 400 * scale - 4 * scale, top, 400 * scale, high, 84)
            + f'<path d="M{x + w - 26 * scale:.1f} {top:.1f}H{x + w:.1f}l{-7 * scale:.1f} {high:.1f}H{x + w - 26 * scale:.1f}z" fill="#e0241c"/>')


def card(t: str, name: str, img: Image.Image, desc: str, words: list[str], n: int) -> str:
    c = THEMES[t]
    W, H = 411, 366
    iw, ih = W - 34, 212
    lines = wrap("sans", desc, 16.5, W - 48)[:2]
    used = {"serif": name, "sans": desc + "".join(words) + fmt(n)}
    body = f"""<defs>{style(used)}</defs>
{panel(c, W, H)}
{art.image(img, 17, 17, iw, ih, 78)}
<rect x="17.5" y="17.5" width="{iw - 1}" height="{ih - 1}" fill="none" stroke="{c['line']}"/>
{text('serif', name, 24, 262, 23, c['title'])}
{stars(c, n, W - 24, 261)}
{''.join(text('sans', s, 24, 288 + i * 21, 16.5, c['soft']) for i, s in enumerate(lines))}
{tags(c, words, 24, 341, W - 48)}"""
    return svg(W, H, f"{name}: {desc} {fmt(n)} stars", body)


def mini(t: str, name: str, desc: str, words: list[str], n: int) -> str:
    c = THEMES[t]
    W, H = 411, 142
    lines = wrap("sans", desc, 16.5, W - 48)[:2]
    used = {"serif": name, "sans": desc + "".join(words) + fmt(n)}
    body = f"""<defs>{style(used)}</defs>
{panel(c, W, H)}
{text('serif', name, 24, 42, 20, c['title'])}
{stars(c, n, W - 24, 41)}
{''.join(text('sans', s, 24, 67 + i * 21, 16.5, c['soft']) for i, s in enumerate(lines))}
{tags(c, words, 24, 118, W - 48)}"""
    return svg(W, H, f"{name}: {desc} {fmt(n)} stars", body)


ICONS = {
    "star": "M7 1.2l1.75 3.55 3.92.57-2.84 2.76.67 3.9L7 10.13 3.5 11.98l.67-3.9L1.33 5.32l3.92-.57z",
    "commit": "M7 .8c2.4 3.4 4.6 5.7 4.6 8.2a4.6 4.6 0 0 1-9.2 0C2.4 6.500 4.600 4.200 7 .8z",
    "users": "M5 6.4a2.3 2.3 0 1 0 0-4.600a2.300 2.300 0 1 0 0 4.600zM.8 12.400c0-2.600 1.800-4.500 4.200-4.500s4.200 1.900 4.200 4.500zM9.400 6.300a2.200 2.200 0 1 0 0-4.300 3.900 3.900 0 0 1 0 4.300zM10.500 12.400c0-1.800-.5-3.400-1.500-4.400 2.600-.300 4.300 1.700 4.300 4.400z",
    "box": "M7 .8l5.800 3.200v6L7 13.200 1.200 10V4z",
}


def stats(t: str, d: dict) -> str:
    c = THEMES[t]
    W, H = 411, 352
    today = dt.date.today().strftime("%-d %B %Y")
    metrics = [("star", "Stars earned", fmt(d["total_stars"])),
               ("commit", "Contributions this year", fmt(d["contrib"])),
               ("users", "Followers", fmt(d["followers"])),
               ("box", "Public projects", str(d["repos"]))]
    cells, mx, my = [], W / 2, 158
    for i, (icon, label, value) in enumerate(metrics):
        x, y = W * (.27 + .46 * (i % 2)), 88 + i // 2 * 134
        cells.append(f'<path transform="translate({x - 9:.1f} {y - 48}) scale(1.28)" d="{ICONS[icon]}" fill="{c["blood"]}"/>'
                     + text("serif", value, x, y + 12, 42, c["title"], "middle")
                     + text("sans", label, x, y + 36, 15.5, c["soft"], "middle"))
    used = {"serif": "".join(m[2] for m in metrics), "sans": "".join(m[1] for m in metrics) + "Updated " + today}
    body = f"""<defs>{style(used)}</defs>
{panel(c, W, H)}
<path d="M32 {my}H{W - 32}M{mx} 32V{H - 64}" stroke="{c['hair']}"/>
{art.image(art.piece('kit-knob-on'), mx - 15, my - 15, 30, 30, 88)}
{"".join(cells)}
{text('sans', 'Updated ' + today, mx, H - 30, 14.5, c['faint'], 'middle')}"""
    return svg(W, H, f"{fmt(d['total_stars'])} stars, {fmt(d['contrib'])} contributions this year, "
                     f"{d['followers']} followers, {d['repos']} public projects", body)


def languages(t: str, d: dict) -> str:
    c = THEMES[t]
    W, H, scale = 411, 352, .5
    total = sum(d["langs"].values()) or 1
    top = sorted(d["langs"].items(), key=lambda kv: -kv[1])[:5]
    top.append(("Other", total - sum(v for _, v in top)))
    title, note = "Languages", "By bytes of code across my public projects"
    w, h = W - 46, 64 * scale
    under, over, (start, end) = art.blade(w, scale)
    rows = []
    for i, (name, size) in enumerate(top):
        full = (end - start) * size / total
        rows.append(f"""<g transform="translate(23 {87 + i * 41})"><use href="#under"/>
<g clip-path="url(#b)"><g transform="translate({full - (end - start):.1f} 0)"><g class="flow" style="--dry:-{full:.0f}px;animation-delay:{.2 + i * .07:.2f}s"><use href="#blood"/></g></g></g>
<use href="#over"/>{text('sans', name, start + 4, 7, 15.5, c['ink'])}{text('sans', f'{size / total:.1%}', w - 2, 7, 15.5, c['soft'], 'end')}</g>""")
    used = {"caps": title, "sans": note + "".join(n for n, _ in top) + "0123456789.%"}
    body = f"""<defs>{style(used)}
<clipPath id="b"><rect x="{start:.1f}" width="{end - start:.1f}" height="{h}"/></clipPath>
{art.image(under, 0, 0, w, h, 84, 'id="under"')}{art.image(over, 0, 0, w, h, 84, 'id="over"')}
<g id="blood">{blood(start, end - start, h, scale)}</g></defs>
{panel(c, W, H)}
{text('caps', title, W / 2, 42, 17, c['soft'], 'middle')}
{text('sans', note, W / 2, 63, 14.5, c['faint'], 'middle')}
{"".join(rows)}"""
    return svg(W, H, "Languages by bytes of code: " + ", ".join(f"{n} {v / total:.1%}" for n, v in top), body)


def main() -> None:
    d = collect()
    name, branch, path, focus, desc, words = NEWEST
    shot = cover(fetch(f"{RAW}/{name}/{branch}/{path}"), 1050, 580, focus)
    for t in THEMES:
        write(f"newest-{t}.svg", newest(t, name, shot, desc, words, d["stars"].get(name, 0)), DIST)
    for name, branch, path, focus, desc, words in FEATURED:
        shot = cover(fetch(f"{RAW}/{name}/{branch}/{path}"), 660, 371, focus)
        for t in THEMES:
            write(f"card-{name}-{t}.svg", card(t, name, shot, desc, words, d["stars"].get(name, 0)), DIST)
    for name, desc, words in MORE:
        for t in THEMES:
            write(f"mini-{name}-{t}.svg", mini(t, DISPLAY_NAME.get(name, name), desc, words, d["stars"].get(name, 0)), DIST)
    for t in THEMES:
        write(f"languages-{t}.svg", languages(t, d), DIST)
        write(f"stats-{t}.svg", stats(t, d), DIST)
    print(json.dumps({k: d[k] for k in ("total_stars", "followers", "repos", "contrib")}))


if __name__ == "__main__":
    main()
