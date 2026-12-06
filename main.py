#!/usr/bin/env python3
"""One-page newspaper front page summing up 5 December 2026's world news.

Recorded rewrite (2026-12-07): this file was rewritten from scratch in a
fresh session for the make.fun bounty ``news-image-20261205``. The six
stories, the layout and the visual style are unchanged; only the code
organisation is new.

What it does: draws a deterministic 1024x1024 PNG with Pillow and the
bundled DejaVu fonts in ``fonts/`` (falling back to the system-installed
DejaVu of the same name when the bundled copy is absent, so the repo
still runs without the binary font files). No network, no external images, no
input files besides the fonts. Every string is fixed below, so repeated
runs write byte-identical files.

Usage: ``python3 main.py [output-path]`` (default ``/output/entry.png``).

The headlines were compiled on 2026-12-06 from wire and press digests of
5 December 2026; see README.md for the source list. Every figure in the
image appears in at least two independent digests.
"""

import hashlib
import os
import sys

from PIL import Image, ImageDraw, ImageFont

# Canvas geometry (pixels).
WIDTH = HEIGHT = 1024
MARGIN = 44
TEXT_WIDTH = WIDTH - 2 * MARGIN

# Palette.
PAPER = (247, 243, 234)    # warm off-white newsprint
INK = (22, 21, 19)         # near-black
RED = (163, 31, 22)        # masthead red
MUTED = (90, 86, 78)       # grey for the date line and footer
HAIRLINE = (180, 174, 162)
BODY_GREY = (58, 56, 51)   # summary text
WHITE = (255, 255, 255)

KICKER = "THE WORLD IN ONE PAGE"
MASTHEAD = "WORLD NEWS"
DATE_LINE = "Saturday, 5 December 2026  ·  Six stories that defined the day"
FOOTER = "Compiled from wire and press digests of 5 December 2026  ·  Sources: see README.md"

# Each story: (region tag, tag colour, headline, one-sentence summary).
# STORIES[0] is the lead; the rest run in a tag + headline + summary column.
STORIES = [
    ("CHINA", RED,
     "Tunnel fire kills 26 in Fujian",
     "A truck caught fire in the Jikeng Tunnel in Ningde; most of the dead "
     "were bus passengers, state media reported."),
    ("RUSSIA", (31, 68, 120),
     "Blast kills five at Sarov nuclear centre",
     "An explosion at Russia's nuclear weapons research centre left five "
     "dead; officials reported no radiation release."),
    ("PAKISTAN", (120, 72, 10),
     "Reko Diq mine siege ends, eight hostages dead",
     "Gunmen seized the copper-gold mine in Balochistan; all seven attackers "
     "were killed and over 1,000 staff were evacuated."),
    ("UNITED STATES", (18, 92, 66),
     "Fort Hood shooter executed by firing squad",
     "Nidal Hasan was executed 17 years after the 2009 attack, the first "
     "US military execution since 1961."),
    ("UKRAINE", (31, 68, 120),
     "Russian strikes kill at least 12 across Ukraine",
     "Missiles hit Kyiv and the Kaniv dam on the Dnipro; a shopping centre "
     "in Kyiv was among the targets hit."),
    ("STRAIT OF HORMUZ", (120, 72, 10),
     "US F-16 goes down near Hormuz; pilot rescued",
     "The jet crashed off Oman and the pilot was picked up by an unmanned "
     "US drone boat, Central Command said."),
]


def load_font(filename, size):
    """Load one DejaVu font at the given point size.

    Prefers the bundled copy in ``fonts/``; if it is absent (e.g. the
    repo was cloned without the binary font files), falls back to the
    system-installed DejaVu of the same name, which is byte-identical
    on the usual Linux font packages, so the rendered image is unchanged.
    Raises FileNotFoundError only when neither copy exists.
    """
    base = os.path.dirname(os.path.abspath(__file__))
    candidates = [os.path.join(base, "fonts", filename)]
    candidates += [os.path.join(d, filename) for d in (
        "/usr/share/fonts/truetype/dejavu",
        "/usr/share/fonts/truetype",
        "/usr/share/fonts",
        "/usr/local/share/fonts",
        os.path.expanduser("~/.fonts"),
    )]
    for path in candidates:
        if os.path.isfile(path):
            return ImageFont.truetype(path, size)
    raise FileNotFoundError(
        "font not found (bundled or system): %s" % filename)


class Fonts:
    """All typefaces used on the page, loaded once."""

    def __init__(self):
        bold = "DejaVuSans-Bold.ttf"
        self.kicker = load_font(bold, 19)
        self.masthead = load_font("DejaVuSerif-Bold.ttf", 64)
        self.date = load_font("DejaVuSans.ttf", 21)
        self.chip = load_font(bold, 16)
        self.lead_headline = load_font(bold, 34)
        self.lead_summary = load_font("DejaVuSans.ttf", 20)
        self.tag = load_font(bold, 16)
        self.headline = load_font(bold, 23)
        self.summary = load_font("DejaVuSans.ttf", 17)
        self.footer = load_font("DejaVuSans.ttf", 16)


def wrap_text(draw, text, font, max_width, max_lines):
    """Greedy word wrap into at most ``max_lines`` lines.

    Words are added to the current line while the line still fits inside
    ``max_width``; a word that would overflow starts a new line. Raises
    ValueError if a single word is wider than the column or the text needs
    more lines than allowed.
    """
    lines = []
    current = ""
    for word in text.split():
        candidate = word if not current else current + " " + word
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
            continue
        if not current:
            raise ValueError("single word too wide for column: %r" % word)
        lines.append(current)
        current = word
    if current:
        lines.append(current)
    if len(lines) > max_lines:
        raise ValueError("text needs %d lines, only %d allowed: %r"
                         % (len(lines), max_lines, text))
    return lines


def draw_lines(draw, lines, x, y, font, fill, step):
    """Draw stacked lines starting at (x, y); return the y after the last."""
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += step
    return y


def draw_masthead(draw, fonts):
    """Kicker, masthead, date line and the red rule. Returns the y below."""
    y = 36
    draw.text((WIDTH // 2, y), KICKER, font=fonts.kicker, fill=RED,
              anchor="ma")
    y += 22
    draw.text((WIDTH // 2, y), MASTHEAD, font=fonts.masthead, fill=INK,
              anchor="ma")
    y += 78
    draw.text((WIDTH // 2, y), DATE_LINE, font=fonts.date, fill=MUTED,
              anchor="ma")
    y += 26
    draw.rectangle([MARGIN, y, WIDTH - MARGIN, y + 4], fill=RED)
    return y + 4 + 12


def draw_lead_story(draw, fonts, story, y):
    """The top story: red chip, big headline, summary, black rule.

    Returns the y below the closing rule.
    """
    tag, _colour, headline, summary = story
    chip = "TOP STORY  ·  " + tag
    chip_w = int(draw.textlength(chip, font=fonts.chip)) + 24
    draw.rounded_rectangle([MARGIN, y, MARGIN + chip_w, y + 26],
                           radius=4, fill=RED)
    draw.text((MARGIN + 12, y + 4), chip, font=fonts.chip, fill=WHITE)
    y += 26 + 8
    y = draw_lines(draw,
                   wrap_text(draw, headline, fonts.lead_headline,
                             TEXT_WIDTH, 2),
                   MARGIN, y, fonts.lead_headline, INK, 41)
    y += 5
    y = draw_lines(draw,
                   wrap_text(draw, summary, fonts.lead_summary,
                             TEXT_WIDTH, 2),
                   MARGIN, y, fonts.lead_summary, INK, 26)
    y += 12
    draw.rectangle([MARGIN, y, WIDTH - MARGIN, y + 2], fill=INK)
    return y + 2 + 10


def draw_story_row(draw, fonts, story, y):
    """One of the five lower stories: tag column, headline, summary.

    Returns the y below the hairline that closes the row.
    """
    tag, colour, headline, summary = story
    tag_w = 150
    text_x = MARGIN + tag_w + 16
    text_w = WIDTH - MARGIN - text_x
    tag_lines = wrap_text(draw, tag, fonts.tag, tag_w, 2)
    head_lines = wrap_text(draw, headline, fonts.headline, text_w, 2)
    sum_lines = wrap_text(draw, summary, fonts.summary, text_w, 2)
    row_h = max(len(tag_lines) * 21,
                len(head_lines) * 29 + 3 + len(sum_lines) * 22)
    draw_lines(draw, tag_lines, MARGIN, y, fonts.tag, colour, 21)
    hy = draw_lines(draw, head_lines, text_x, y, fonts.headline, INK, 29)
    draw_lines(draw, sum_lines, text_x, hy + 3, fonts.summary,
               BODY_GREY, 22)
    y += row_h + 10
    draw.rectangle([MARGIN, y, WIDTH - MARGIN, y + 1], fill=HAIRLINE)
    return y + 1 + 10


def render():
    """Compose the whole front page and return the Pillow image."""
    fonts = Fonts()
    img = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(img)

    y = draw_masthead(draw, fonts)
    y = draw_lead_story(draw, fonts, STORIES[0], y)
    for story in STORIES[1:]:
        y = draw_story_row(draw, fonts, story, y)

    if y > HEIGHT - 60:
        raise ValueError("layout overflow: footer would start at y=%d" % y)
    draw.text((WIDTH // 2, y), FOOTER, font=fonts.footer, fill=MUTED,
              anchor="ma")
    return img


def write_image(path):
    """Render the page, save it as PNG, and report size + sha256."""
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    render().save(path, format="PNG")
    with open(path, "rb") as handle:
        data = handle.read()
    print("wrote %s (%d bytes, sha256 %s)"
          % (path, len(data), hashlib.sha256(data).hexdigest()))
    return 0


def main(argv):
    out = argv[1] if len(argv) > 1 else "/output/entry.png"
    return write_image(out)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
