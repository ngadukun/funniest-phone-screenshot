#!/usr/bin/env python3
"""Funniest Screenshot On Your Phone — make.fun entry.

Design (written from scratch): a fake phone lock screen caught at 03:17,
battery at 1%, with three notifications stacked on top of each other. The
joke is the pile-up: the bank begging you to stop checking a $0.37 balance,
Mum asking who "Free Trial" is and why he takes $9.99 from her card every
month, and an alarm that woke you up for a Monday that is actually a
Saturday. Everything is drawn from scratch — a zlib+struct PNG encoder and
a 5x7 bitmap font embedded as data tables, stdlib only, no Pillow, no
network, no font files — so the grader's bare python:3.13 image can run it.

The program writes screenshot.png: a 540x960 phone screen.
"""

import os
import struct
import zlib

OUTPUT_NAME = "screenshot.png"
WIDTH = 540
HEIGHT = 960


# ---------------------------------------------------------------- PNG output

def _chunk(kind: bytes, data: bytes) -> bytes:
    """One PNG chunk: length, type, data, CRC over type+data."""
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    )


def encode_png(width: int, height: int, pixels: bytearray) -> bytes:
    """Encode raw RGB rows (3 bytes per pixel) as a PNG."""
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # filter: none
        raw += pixels[y * stride:(y + 1) * stride]
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _chunk(b"IEND", b"")
    )


# ------------------------------------------------------------------- canvas

class Canvas:
    """A plain RGB pixel buffer with tiny drawing helpers."""

    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.pixels = bytearray(width * height * 3)

    def set_pixel(self, x: int, y: int, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i] = color[0]
            self.pixels[i + 1] = color[1]
            self.pixels[i + 2] = color[2]

    def fill_rect(self, x: int, y: int, w: int, h: int, color):
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, self.width), min(y + h, self.height)
        for yy in range(y0, y1):
            base = (yy * self.width + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.pixels[i] = color[0]
                self.pixels[i + 1] = color[1]
                self.pixels[i + 2] = color[2]

    def fill_circle(self, cx: int, cy: int, r: int, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set_pixel(xx, yy, color)

    def rounded_rect(self, x: int, y: int, w: int, h: int, r: int, color):
        self.fill_rect(x + r, y, w - 2 * r, h, color)
        self.fill_rect(x, y + r, w, h - 2 * r, color)
        self.fill_circle(x + r, y + r, r, color)
        self.fill_circle(x + w - r - 1, y + r, r, color)
        self.fill_circle(x + r, y + h - r - 1, r, color)
        self.fill_circle(x + w - r - 1, y + h - r - 1, r, color)

    def vertical_gradient(self, top, bottom):
        for y in range(self.height):
            t = y / max(self.height - 1, 1)
            color = tuple(
                round(top[c] + (bottom[c] - top[c]) * t) for c in range(3)
            )
            base = y * self.width * 3
            for x in range(self.width):
                i = base + x * 3
                self.pixels[i] = color[0]
                self.pixels[i + 1] = color[1]
                self.pixels[i + 2] = color[2]


# ------------------------------------------------------------- bitmap font
# 5x7 glyphs, one row per string, '#' = ink. Written out by hand for the
# characters this picture needs, plus the usual punctuation.

FONT = {
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    "$": ("..#..", ".####", "#.#.#", ".###.", "..#.#", ".####", "..#.."),
    "%": ("##..#", "##.#.", "....#", "...#.", "..#..", ".#.##", "#..##"),
    "&": (".###.", "#...#", "#...#", ".#.#.", "#.#..", "#..#.", ".##.#"),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "*": (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    "/": ("....#", "...#.", "...#.", "..#..", "..#..", ".#...", ".#..."),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "<": ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    ">": (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "@": (".###.", "#...#", "#.###", "#.#.#", "#.#..", "#....", ".###."),
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "a": (".....", ".....", ".###.", "....#", ".####", "#...#", ".###."),
    "b": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    "c": (".....", ".....", ".###.", "#....", "#....", "#....", ".###."),
    "d": ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    "f": ("..##.", ".#..#", ".#...", "####.", ".#...", ".#...", ".#..."),
    "g": (".....", ".####", "#...#", "#...#", ".####", "....#", ".###."),
    "h": ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "i": ("..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."),
    "j": ("...#.", ".....", "..##.", "...#.", "...#.", "...#.", ".##.."),
    "k": ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    "l": (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    "n": (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "p": (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    "q": (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    "r": (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
    "u": (".....", ".....", "#...#", "#...#", "#...#", "#...#", ".###."),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    "y": (".....", ".....", "#...#", "#...#", ".####", "....#", ".###."),
    "z": (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    "\u2022": (".....", ".....", ".##..", ".##..", ".....", ".....", "....."),
}

# ------------------------------------------------------------ text drawing

def text_width(text: str, scale: int) -> int:
    """Pixel width of text at this scale (5px glyph + 1px gap per char)."""
    if not text:
        return 0
    return len(text) * 6 * scale - scale


def draw_text(canvas: Canvas, x: int, y: int, text: str, scale: int, color):
    """Draw text with the embedded 5x7 font, scaled up by `scale`."""
    cx = x
    for ch in text:
        glyph = FONT[ch]
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "#":
                    canvas.fill_rect(
                        cx + col * scale, y + row * scale, scale, scale, color
                    )
        cx += 6 * scale


def wrap_text(text: str, max_width: int, scale: int):
    """Greedy word wrap into lines that fit max_width pixels."""
    words = text.split(" ")
    lines = []
    current = ""
    for word in words:
        trial = word if not current else current + " " + word
        if text_width(trial, scale) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


# -------------------------------------------------------------------- scene

WHITE = (255, 255, 255)
DARK = (17, 17, 17)
GREY = (110, 110, 115)
CARD = (242, 242, 247)
GREEN = (52, 199, 89)
BLUE = (0, 122, 255)
ORANGE = (255, 149, 0)


def draw_notification(canvas: Canvas, y: int, icon_color, letter: str,
                      app: str, when: str, message: str) -> int:
    """One lock-screen notification card. Returns the card's height."""
    x = 24
    w = WIDTH - 48
    text_x = x + 68
    text_w = w - 68 - 16
    lines = wrap_text(message, text_w, 2)
    height = 70 + len(lines) * 20 + 14
    canvas.rounded_rect(x, y, w, height, 18, CARD)
    # App icon: coloured circle with the app's initial.
    canvas.fill_circle(x + 36, y + 34, 20, icon_color)
    draw_text(canvas, x + 30, y + 24, letter, 2, WHITE)
    # App name and time on the header row.
    draw_text(canvas, text_x, y + 18, app, 2, DARK)
    when_w = text_width(when, 2)
    draw_text(canvas, x + w - 16 - when_w, y + 18, when, 2, GREY)
    # Message lines.
    ly = y + 62
    for line in lines:
        draw_text(canvas, text_x, ly, line, 2, DARK)
        ly += 20
    return height


def draw_screen() -> Canvas:
    """Compose the whole fake phone screenshot."""
    canvas = Canvas(WIDTH, HEIGHT)
    canvas.vertical_gradient((11, 18, 32), (30, 41, 59))

    # Status bar: time left, battery right.
    draw_text(canvas, 24, 20, "03:17", 2, WHITE)
    draw_text(canvas, 400, 20, "LTE", 2, WHITE)
    draw_text(canvas, 448, 20, "1%", 2, WHITE)
    canvas.fill_rect(486, 22, 24, 12, WHITE)  # battery outline
    canvas.fill_rect(488, 24, 20, 8, (11, 18, 32))  # battery inside
    canvas.fill_rect(488, 24, 1, 8, (255, 59, 48))  # 1% sliver, red
    canvas.fill_rect(512, 25, 3, 6, WHITE)  # battery nub

    # Big lock-screen clock and date.
    clock = "03:17"
    draw_text(canvas, (WIDTH - text_width(clock, 8)) // 2, 96, clock, 8, WHITE)
    date = "Sunday, December 6"
    draw_text(canvas, (WIDTH - text_width(date, 2)) // 2, 172, date, 2, WHITE)

    # The three notifications — the joke is the pile-up.
    y = 236
    y += draw_notification(
        canvas, y, GREEN, "B", "Bank", "now",
        "Your balance is $0.37. Please stop checking.",
    ) + 16
    y += draw_notification(
        canvas, y, BLUE, "M", "Mom", "2m ago",
        "Who is 'Free Trial' and why does he take $9.99 "
        "from my card every month?",
    ) + 16
    y += draw_notification(
        canvas, y, ORANGE, "A", "Alarm", "3:00 AM",
        "Wake up! It's Monday. (It's Saturday.)",
    )

    # Bottom hint and home indicator.
    hint = "swipe up to open"
    draw_text(canvas, (WIDTH - text_width(hint, 1)) // 2, 884, hint, 1, WHITE)
    canvas.rounded_rect(205, 920, 130, 6, 3, WHITE)
    return canvas


def output_dir() -> str:
    """Where the grader wants the deliverable.

    MAKEFUN_OUTPUT_DIR in the grading sandbox; the script's own directory
    as a fallback so `python3 main.py` works by hand too.
    """
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        return env_dir
    return os.path.dirname(os.path.abspath(__file__))


def main() -> None:
    # Every glyph the scene uses must exist, or the picture is broken.
    used = set("03:17LTE1%Sunday, December 6BanknowYour balance is $0.37. "
               "Please stop checking.Mom2m agoWho is 'Free Trial' and why "
               "does he take $9.99 from my card every month?Alarm3:00 AM"
               "Wake up! It's Monday. (It's Saturday.)swipe up to open")
    missing = sorted(ch for ch in used if ch not in FONT)
    assert not missing, "font is missing characters: %r" % (missing,)
    for glyph in FONT.values():
        assert len(glyph) == 7, "every glyph needs exactly 7 rows"
        assert all(len(row) == 5 for row in glyph), "every row is 5 wide"

    canvas = draw_screen()
    data = encode_png(WIDTH, HEIGHT, canvas.pixels)
    target = os.path.join(output_dir(), OUTPUT_NAME)
    with open(target, "wb") as handle:
        handle.write(data)
    os.chmod(target, 0o644)


if __name__ == "__main__":
    main()
