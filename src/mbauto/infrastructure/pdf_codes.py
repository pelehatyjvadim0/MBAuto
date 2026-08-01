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
_GS = "\x1d"
_GS1_FIXED_LENGTHS = {"01": 14}
_GS1_VARIABLE_IDENTIFIERS = ("240", "21")


def _unparenthesized_gs1_values(decoded_data: str) -> dict[str, str]:
    values: dict[str, str] = {}
    element_string = decoded_data.replace("<GS>", _GS)
    position = 0
    identifiers = (*_GS1_FIXED_LENGTHS, *_GS1_VARIABLE_IDENTIFIERS)

    while position < len(element_string):
        if element_string[position] == _GS:
            position += 1
            continue

        identifier = next(
            (
                candidate
                for candidate in identifiers
                if element_string.startswith(candidate, position)
            ),
            None,
        )
        if identifier is None:
            break

        position += len(identifier)
        fixed_length = _GS1_FIXED_LENGTHS.get(identifier)
        if fixed_length is not None:
            value = element_string[position : position + fixed_length]
            if len(value) != fixed_length:
                break
            position += fixed_length
        else:
            end = element_string.find(_GS, position)
            if end == -1:
                end = len(element_string)
            value = element_string[position:end]
            position = end

        if value:
            values[identifier] = value

    return values


def _gs1_value(decoded_data: str, application_identifier: str) -> str | None:
    match = re.search(
        rf"\({application_identifier}\)(.*?)(?=\(\d{{2,4}}\)|\x1d|$)",
        decoded_data,
    )
    if match is not None:
        return match.group(1).strip() or None
    return _unparenthesized_gs1_values(decoded_data).get(application_identifier)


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
