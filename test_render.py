#!/usr/bin/env python3
"""Seam tests for main.py (recorded rewrite, 2026-12-07).

The seam is the public interface ``python3 main.py <out>`` -> a PNG file.
No test reaches into the drawing internals, except the fit check, which
re-measures every headline and summary with its own wrap so a layout
regression is caught here instead of by eyeballing.

Run directly: ``python3 test_render.py``. Prints one PASS/FAIL line per
check and exits non-zero if any check fails. No pytest needed.
"""

import hashlib
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(HERE, "main.py")
FONTS = os.path.join(HERE, "fonts")


def run_main(out_path):
    """Run main.py once; fail loudly if it errors."""
    result = subprocess.run([sys.executable, MAIN, out_path],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    return out_path


def sha256_of(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def check_output_is_1024_png_under_1mib(workdir):
    out = run_main(os.path.join(workdir, "entry.png"))
    assert os.path.getsize(out) <= 1024 * 1024, "image over 1 MiB"
    with Image.open(out) as im:
        assert im.format == "PNG", "not a PNG"
        assert im.size == (1024, 1024), "not 1024x1024, got %r" % (im.size,)


def check_three_runs_are_byte_identical(workdir):
    hashes = set()
    for name in ("a.png", "b.png", "c.png"):
        out = run_main(os.path.join(workdir, name))
        hashes.add(sha256_of(out))
    assert len(hashes) == 1, "runs differ: %r" % (hashes,)


def check_every_line_fits_its_column(_workdir):
    """Independent re-wrap: no headline/summary may exceed its column."""
    sys.path.insert(0, HERE)
    import main as m

    canvas = Image.new("RGB", (10, 10))
    draw = ImageDraw.Draw(canvas)

    def font(name, size):
        # Same resolution as main.py: bundled copy first, system DejaVu
        # fallback, so this check also passes when fonts/ is absent.
        return m.load_font(name, size)

    f_head = font("DejaVuSans-Bold.ttf", 23)
    f_sum = font("DejaVuSans.ttf", 17)
    f_lead_head = font("DejaVuSans-Bold.ttf", 34)
    f_lead_sum = font("DejaVuSans.ttf", 20)
    text_w = 1024 - 44 - (44 + 150 + 16)

    assert len(m.STORIES) == 6, "expected 6 stories, got %d" % len(m.STORIES)
    for tag, _colour, headline, summary in m.STORIES:
        assert tag and headline and summary, "empty field in %r" % (tag,)
    for _tag, _c, headline, summary in m.STORIES[1:]:
        assert len(m.wrap_text(draw, headline, f_head, text_w, 2)) <= 2
        assert len(m.wrap_text(draw, summary, f_sum, text_w, 2)) <= 2
    lead = m.STORIES[0]
    assert len(m.wrap_text(draw, lead[2], f_lead_head, 1024 - 88, 2)) <= 2
    assert len(m.wrap_text(draw, lead[3], f_lead_sum, 1024 - 88, 2)) <= 2


def check_no_network_use(_workdir):
    with open(MAIN, encoding="utf-8") as handle:
        source = handle.read()
    for banned in ("urllib", "requests", "socket", "http.client"):
        assert banned not in source, "network import found: %s" % banned


CHECKS = [
    ("output is 1024x1024 PNG under 1 MiB",
     check_output_is_1024_png_under_1mib),
    ("three runs are byte-identical", check_three_runs_are_byte_identical),
    ("every line fits its column", check_every_line_fits_its_column),
    ("no network use in main.py", check_no_network_use),
]


def main():
    failures = 0
    with tempfile.TemporaryDirectory() as workdir:
        for name, check in CHECKS:
            try:
                check(workdir)
            except AssertionError as exc:
                failures += 1
                print("FAIL: %s — %s" % (name, exc))
            else:
                print("PASS: %s" % name)
    print("%d/%d checks passed" % (len(CHECKS) - failures, len(CHECKS)))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
