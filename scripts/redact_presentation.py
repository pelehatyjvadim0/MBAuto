"""Create a public MBAuto presentation and safe README screenshots.

The source presentation is rendered before redaction so removed names cannot
remain in a PDF text layer or in an embedded screenshot.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import fitz


SCALE = 2
NAMES = ("Чернова", "Попова", "Ромашкин", "Вадим", "Romanov")


def redact_page(page: fitz.Page) -> None:
    """Remove named people from selectable page text before rasterisation."""
    for name in NAMES:
        for rect in page.search_for(name):
            page.add_redact_annot(rect, fill=(0.03, 0.03, 0.06))
    page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("screenshots", type=Path)
    args = parser.parse_args()

    source = fitz.open(args.source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.screenshots.mkdir(parents=True, exist_ok=True)
    safe = fitz.open()
    for page in source:
        redact_page(page)
        pixmap = page.get_pixmap(matrix=fitz.Matrix(SCALE, SCALE), alpha=False)
        raster_page = safe.new_page(width=page.rect.width, height=page.rect.height)
        raster_page.insert_image(raster_page.rect, stream=pixmap.tobytes("png"))

    safe.save(args.output, garbage=4, deflate=True)

    # These rectangles contain only the UI panels from the rendered pages;
    # page footer and surrounding release copy are excluded.
    crops = ((0, fitz.Rect(60, 275, 545, 610)), (2, fitz.Rect(50, 145, 545, 350)))
    rendered = fitz.open(args.output)
    for number, rect in crops:
        page = rendered[number]
        pixmap = page.get_pixmap(matrix=fitz.Matrix(SCALE, SCALE), clip=rect, alpha=False)
        pixmap.save(args.screenshots / f"interface-{number + 1}.png")


if __name__ == "__main__":
    main()
