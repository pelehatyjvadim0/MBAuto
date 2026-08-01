import pytest


@pytest.mark.parametrize(
    ("barcode_format", "payload", "expected_fields"),
    [
        (
            "DataMatrix",
            "(01)04600000000001(21)SERIAL-01(240)DEMO-01",
            ("DEMO-01", "04600000000001", "SERIAL-01"),
        ),
        (
            "DataMatrix",
            "010460000000000121SERIAL\x1d240DEMO",
            ("DEMO", "04600000000001", "SERIAL"),
        ),
        (
            "QRCode",
            "ARTICLE=DEMO-QR; GTIN=04600000000002; SERIAL=SERIAL-02",
            ("DEMO-QR", "04600000000002", "SERIAL-02"),
        ),
    ],
)
def test_decode_pdf_codes_reads_supported_codes_and_search_fields(
    tmp_path, barcode_format: str, payload: str, expected_fields: tuple[str, str, str]
) -> None:
    import pymupdf
    import zxingcpp

    from mbauto.infrastructure.pdf_codes import decode_pdf_codes

    barcode = zxingcpp.create_barcode(
        payload,
        getattr(zxingcpp.BarcodeFormat, barcode_format),
    )
    image = zxingcpp.write_barcode_to_image(barcode, scale=8)
    height, width = image.shape
    pixmap = pymupdf.Pixmap(pymupdf.csGRAY, width, height, bytes(image), False)
    pdf_path = tmp_path / f"{barcode_format}.pdf"
    document = pymupdf.open()
    page = document.new_page(width=300, height=300)
    page.insert_image(pymupdf.Rect(60, 60, 240, 240), pixmap=pixmap)
    document.save(pdf_path)
    document.close()

    decoded = decode_pdf_codes(pdf_path)

    assert len(decoded) == 1
    assert decoded[0].decoded_data.replace("<GS>", "\x1d") == payload
    assert (decoded[0].artikul, decoded[0].gtin, decoded[0].serial) == expected_fields
