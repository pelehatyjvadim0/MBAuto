"""Decode QR and DataMatrix symbols rendered on local PDF pages."""

from __future__ import annotations

import re
from pathlib import Path

import pymupdf
import zxingcpp

from mbauto.domain.documents.models import DecodedCode

_SUPPORTED_FORMATS = zxingcpp.BarcodeFormats(
    [zxingcpp.BarcodeFormat.QRCode, zxingcpp.BarcodeFormat.DataMatrix]
)
_RENDER_MATRIX = pymupdf.Matrix(2, 2)


def _gs1_value(decoded_data: str, application_identifier: str) -> str | None:
    match = re.search(
        rf"\({application_identifier}\)(.*?)(?=\(\d{{2,4}}\)|\x1d|$)",
        decoded_data,
    )
    if match is None:
        return None
    return match.group(1).strip() or None


def _labeled_value(decoded_data: str, *labels: str) -> str | None:
    joined_labels = "|".join(re.escape(label) for label in labels)
    match = re.search(
        rf"(?:^|[;|\n])\s*(?:{joined_labels})\s*[:=]\s*([^;|\r\n]+)",
        decoded_data,
        flags=re.IGNORECASE,
    )
    if match is None:
        return None
    return match.group(1).strip() or None


def _decoded_code(decoded_data: str) -> DecodedCode:
    return DecodedCode(
        decoded_data=decoded_data,
        artikul=_gs1_value(decoded_data, "240")
        or _labeled_value(decoded_data, "ARTICLE", "ARTIKUL", "АРТИКУЛ"),
        gtin=_gs1_value(decoded_data, "01") or _labeled_value(decoded_data, "GTIN"),
        serial=_gs1_value(decoded_data, "21")
        or _labeled_value(decoded_data, "SERIAL", "СЕРИЙНЫЙ НОМЕР"),
    )


def decode_pdf_codes(path: str | Path) -> tuple[DecodedCode, ...]:
    """Return unique QR/DataMatrix records found in a PDF, in page order."""

    decoded: list[DecodedCode] = []
    seen: set[str] = set()
    with pymupdf.open(str(path)) as document:
        for page in document:
            pixmap = page.get_pixmap(
                matrix=_RENDER_MATRIX,
                colorspace=pymupdf.csGRAY,
                alpha=False,
            )
            image = memoryview(pixmap.samples).cast(
                "B",
                shape=(pixmap.height, pixmap.width),
            )
            for barcode in zxingcpp.read_barcodes(image, formats=_SUPPORTED_FORMATS):
                value = barcode.text.strip()
                if value and value not in seen:
                    seen.add(value)
                    decoded.append(_decoded_code(value))
    return tuple(decoded)
