"""Draw the profile artwork: the AKL-773 loading one product disk after another.

Usage: python3 scripts/render.py
"""
import base64
import html
import re
import urllib.request
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "scripts"
ASSETS = ROOT / "assets"
LOGIN = "akl773"
SITE = "https://akl773.com"

INK = {"dark": ("#f2f4fa", "#a9b1c3"), "light": ("#15171b", "#50545d")}

# GitHub blocks web fonts inside images, so every word is drawn as a path.
BOLD = instantiateVariableFont(TTFont(HERE / "fonts/SpaceGrotesk.ttf"), {"wght": 700})
BODY = instantiateVariableFont(TTFont(HERE / "fonts/SpaceGrotesk.ttf"), {"wght": 450})
MONO = TTFont(HERE / "fonts/IBMPlexMono-Medium.ttf")

WIDE = dict(
    size=(1280, 640), computer=(500, -28, 0.76),
    name=(56, 262, 140, 128), tagline=(62, 458, 26, 34),
    words=("I build AI products, and the", "backends that keep them running."),
)
NARROW = dict(
    size=(640, 870), computer=(-62, 324, 0.66),
    name=(20, 112, 116, 106), tagline=(26, 286, 32, 42),
    words=("I build AI products, and the", "backends that keep them running."),
)

DISKS = [
    ("Pratibimb", "Insurance book", "on WhatsApp", "blue"),
    ("Papermill", "PDF to Markdown,", "figures linked", "cream"),
    ("ReplyJi", "Answers shop DMs", "from the catalogue", "orange"),
    ("FleetDecks", "Bookings and fleet", "for car rentals", "char"),
    ("VTClock", "Attendance, leave", "and payroll", "char"),
    ("DineQR", "Scan, order,", "live kitchen board", "orange"),
    ("Whisperian", "Reads any page", "aloud, word by word", "cream"),
    ("skillctl", "One skills library,", "every coding agent", "blue"),
]
# What the screen shows while each disk is in, one character per pixel.
ICONS = {
    "Pratibimb": """
.......##.......
.....######.....
...##########...
..############..
.##############.
.##.###..###.##.
.#...#.##.#...#.
.......##.......
.......##.......
.......##..#....
.......##.##....
........###.....""",
    "Papermill": """
...########.....
...#......##....
...#......###...
...#.####...#...
...#........#...
...#.######.#...
...#........#...
...#.###.##.#...
...#.###.##.#...
...#.###....#...
...#........#...
...##########...""",
    "ReplyJi": """
..############..
.#............#.
.#............#.
.#..##.##.##..#.
.#..##.##.##..#.
.#............#.
.#............#.
..####.#######..
.....#.#........
.....##.........
.....#..........
................""",
    "FleetDecks": """
................
....#######.....
...##..#..##....
...#...#...##...
..##...#....##..
.##############.
################
################
###..######..###
.#.##.####.##.#.
...##......##...
................""",
    "VTClock": """
.....######.....
...##......##...
..#....#.....#..
..#....#.....#..
.#.....#......#.
.#.....#......#.
.#.....####...#.
.#............#.
..#..........#..
..#..........#..
...##......##...
.....######.....""",
    "DineQR": """
..####.##.####..
..#..#..#.#..#..
..#..#.#..#..#..
..####.##.####..
........#.......
..##.##.#.#.##..
...#..##.##.#...
.......#........
..####.#.#.##...
..#..#..##..#...
..#..#.#..##....
..####.##.#.##..""",
    "Whisperian": """
......#.........
.....##.....#...
....###..#...#..
.######...#..#..
.######.#..#..#.
.######..#.#..#.
.######..#.#..#.
.######.#..#..#.
.######...#..#..
....###..#...#..
.....##.....#...
......#.........""",
    "skillctl": """
................
.##.............
..##............
...##...........
....##..........
.....##.........
....##..........
...##...........
..##............
.##....#######..
.......#######..
................""",
}
SHOW = 3.4  # seconds each disk stays in, and the smile between rounds

SHELL = {
    "blue": ("#2f49e0", "#1c2fa8"), "cream": ("#ddd6c5", "#aaa392"),
    "orange": ("#f15a2c", "#b63c16"), "char": ("#3b3d46", "#24252c"),
}


def num(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def text(s, x, y, size, font, fill, track=0.0, middle=False):
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    k = size / font["head"].unitsPerEm
    if middle:
        x -= sum(glyphs[cmap[ord(c)]].width * k + track for c in s) / 2
    pen = SVGPathPen(glyphs, num)
    for c in s:
        glyph = glyphs[cmap[ord(c)]]
        glyph.draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += glyph.width * k + track
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>'


def poly(points, fill):
    return f'<path fill="{fill}" d="M{"L".join(f"{num(x)} {num(y)}" for x, y in points)}Z"/>'


def pixels(icon, size):
    """Turn an icon into one path, merging each run of pixels into a single bar."""
    bars = []
    for y, row in enumerate(icon.strip("\n").split("\n")):
        for run in re.finditer("#+", row):
            bars.append(f"M{num(run.start() * size)} {num(y * size)}h{num(len(run[0]) * size)}v{num(size)}h-{num(len(run[0]) * size)}Z")
    return "".join(bars)


def hero(theme, layout):
    ink, sub = INK[theme]
    width, height = layout["size"]
    loop = SHOW * (len(DISKS) + 1)

    def pct(seconds):
        return f"{seconds / loop * 100:.2f}%"

    names = ", ".join(name for name, *_ in DISKS)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="Akhil Singh. {" ".join(layout["words"])} A retro computer loads a disk for each product: {names}.">',
        # A disk slides in, its icon comes up, then the disk ejects as the next one arrives.
        f"<style>.d,.s{{opacity:0;animation:{loop:.1f}s linear infinite both}}.d{{animation-name:d}}.s{{animation-name:s;animation-timing-function:steps(1)}}"
        f"@keyframes d{{0%{{opacity:0;transform:translate(-150px,99px)}}{pct(.2)}{{opacity:1;transform:translate(-125px,82px);animation-timing-function:ease-in}}"
        f"{pct(.75)}{{opacity:1;transform:none}}{pct(3)}{{opacity:1;transform:none;animation-timing-function:ease-out}}"
        f"{pct(3.25)}{{opacity:1;transform:translate(-110px,72px)}}{pct(3.4)},100%{{opacity:0;transform:translate(-140px,92px)}}}}"
        f"@keyframes s{{0%{{opacity:0}}{pct(.85)}{{opacity:1}}{pct(3.05)},100%{{opacity:0}}}}"
        f".f{{animation:f {loop:.1f}s steps(1) infinite}}@keyframes f{{0%{{opacity:1}}{pct(SHOW + .8)}{{opacity:0}}{pct(loop - .35)},100%{{opacity:1}}}}"
        f".e{{transform-origin:0 91px;animation:e {loop:.1f}s steps(1) infinite}}@keyframes e{{0%{{transform:none}}{pct(1.6)}{{transform:scaleY(.12)}}{pct(1.75)},100%{{transform:none}}}}"
        "@media(prefers-reduced-motion:reduce){.d,.s,.f,.e{animation:none}}</style>",
    ]
    x, y, size, lead = layout["name"]
    out += [text("Akhil", x, y, size, BOLD, ink, -size * .047), text("Singh", x, y + lead, size, BOLD, ink, -size * .047)]
    x, y, size, lead = layout["tagline"]
    out += [text(line, x, y + i * lead, size, BODY, sub) for i, line in enumerate(layout["words"])]

    x, y, k = layout["computer"]
    photo = base64.b64encode((HERE / "computer.webp").read_bytes()).decode()
    out.append(f'<g transform="translate({x} {y}) scale({k})"><image width="1100" height="880" href="data:image/webp;base64,{photo}"/>')

    # Everything on the screen follows the tilt of the glass.
    out.append('<g transform="matrix(1 .19 0 1 362 226)" fill="#f4f8ff">')
    out.append('<g class="f"><path class="e" d="M88 56H124V126H88ZM196 56H232V126H196Z"/>'
               '<path d="M79 160H97V178H79ZM88 178H106V187H115V196H205V187H214V178H232V196H214V205H205V214H115V205H106V196H88ZM223 160H241V187H223Z"/></g>')
    for i, (name, *_) in enumerate(DISKS):
        start = f'style="animation-delay:{(i + 1) * SHOW:.1f}s"'
        out.append(f'<g class="s" {start}><path transform="translate(77 34)" d="{pixels(ICONS[name], 11)}"/>{text(name, 165, 220, 34, MONO, "#f4f8ff", middle=True)}</g>')
    out.append("</g>")

    # The disk lies flat, so its label uses the slot and the desk as its two axes.
    out.append('<defs><clipPath id="slot"><path d="M455 598L507 608 685 643 740 654V900H100V598Z"/></clipPath></defs><g clip-path="url(#slot)">')
    for i, (name, _, _, colour) in enumerate(DISKS):
        face, edge = SHELL[colour]
        start = f'style="animation-delay:{(i + 1) * SHOW:.1f}s"'
        # In place, the disk sits wholly behind the slot line.
        out.append(
            f'<g class="d" {start}><g transform="matrix(.982 .193 -.836 .549 636 524)">'
            f'<path fill="{edge}" transform="translate(6 9)" d="M0 0H172V150H0Z"/><path fill="{face}" d="M0 0H172V150H0Z"/>'
            f'<path fill="#f6f2e7" d="M14 62H158V150H14Z"/><path fill="#c9ccd3" d="M44 0H128V44H44Z"/>'
            f'{text(name, 86, 118, 25, BOLD, "#15171b", -.8, middle=True)}</g></g>'
        )
    out.append("</g></g>")
    return "".join(out) + "</svg>\n"


def disk(name, line1, line2, colour, px):
    face, edge = SHELL[colour]
    stripe = "#f15a2c" if colour == "blue" else "#2f49e0"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" viewBox="0 0 300 300" role="img" aria-label="{name}">'
        f'<path fill="{edge}" d="M14 18a8 8 0 0 1 8-8H258L288 40V284a8 8 0 0 1-8 8H22a8 8 0 0 1-8-8Z"/>'
        f'<path fill="{face}" d="M14 14a8 8 0 0 1 8-8H258L288 36V278a8 8 0 0 1-8 8H22a8 8 0 0 1-8-8Z"/>'
        '<path fill="#c9ccd3" d="M84 6H222V84a5 5 0 0 1-5 5H89a5 5 0 0 1-5-5Z"/>'
        f'<path fill="{edge}" d="M178 18H204V76H178Z"/>'
        '<path fill="#f6f2e7" d="M34 118a6 6 0 0 1 6-6H262a6 6 0 0 1 6 6V286H34Z"/>'
        f'<path fill="{stripe}" d="M34 126H268V133H34Z"/>'
        + text(name, 50, 180, 36, BOLD, "#15171b", -1.2)
        + text(line1, 50, 220, 21, BODY, "#4a4d55") + text(line2, 50, 247, 21, BODY, "#4a4d55") + "</svg>\n"
    )


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": LOGIN})
    with urllib.request.urlopen(req, timeout=20) as res:
        return res.read().decode()


def latest_posts(limit=3):
    slugs = list(dict.fromkeys(re.findall(r'href="(/writing/[a-z0-9-]+)"', fetch(f"{SITE}/writing"))))[:limit]
    posts = []
    for slug in slugs:
        title = re.search(r'<meta property="og:title" content="([^"]+)"', fetch(SITE + slug))
        if title:
            posts.append((html.unescape(title[1]), SITE + slug))
    return posts


def update_readme(posts):
    path = ROOT / "README.md"
    lines = "\n".join(f"- [{title}]({url})" for title, url in posts)
    path.write_text(re.sub(
        r"(<!-- posts:start -->\n).*?(\n<!-- posts:end -->)", lambda m: m[1] + lines + m[2], path.read_text(), flags=re.S))


def main():
    ASSETS.mkdir(exist_ok=True)
    for theme in INK:
        (ASSETS / f"hero-{theme}.svg").write_text(hero(theme, WIDE))
        (ASSETS / f"hero-{theme}-narrow.svg").write_text(hero(theme, NARROW))
    for name, line1, line2, colour in DISKS:
        for suffix, px in (("", 200), ("-small", 144)):
            (ASSETS / f"disk-{name.lower()}{suffix}.svg").write_text(disk(name, line1, line2, colour, px))
    try:
        posts = latest_posts()
    except OSError as err:  # the site being down should not fail the run
        print(f"Kept the old posts: {err}")
        posts = []
    if posts:
        update_readme(posts)
    print(f"{len(posts)} posts")


if __name__ == "__main__":
    main()
