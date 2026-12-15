#!/usr/bin/env python3
"""Combine slide thumbnails into one labelled image, two per row, for a visual check.

Usage: python3 -I -B contact_sheet.py <out.png> <thumb1.png> [<thumb2.png> ...]
Needs Pillow (install it in a scratch virtual environment if the system Python lacks it).
"""
import os
import sys

try:
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit("Pillow is not installed: python3 -m venv <scratch>/.venv && <scratch>/.venv/bin/pip install pillow")


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    out, files = argv[0], argv[1:]
    W, H, cols = 800, 450, 2
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (W * cols + 10, (H + 10) * rows), "white")
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGB").resize((W, H))
        x, y = (i % cols) * (W + 10), (i // cols) * (H + 10)
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + W - 1, y + H - 1], outline="red")
        d.text((x + 5, y + 5), os.path.basename(f), fill="red")
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1:])
