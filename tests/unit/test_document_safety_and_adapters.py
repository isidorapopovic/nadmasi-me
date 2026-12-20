"""Unit tests for Phase 5 untrusted-document safety guards and format adapters."""

from __future__ import annotations

import io
import zipfile

import pytest
from openpyxl import Workbook

from procurement_intel.documents import (
    DocLegacyAdapter,
    DocxParserAdapter,
    PdfParserAdapter,
    ScannedPdfOcrAdapter,
    TxtParserAdapter,
    UnsafeDocumentError,
    XlsxParserAdapter,
    detect_magic_type,
    extract_requirements_deterministic,
    validate_file_size,
    validate_safe_extension,
    validate_zip_archive_safe,
)


def _make_minimal_docx(text: str) -> bytes:
    buf = io.BytesIO()
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>"
    )
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", xml.encode("utf-8"))
    return buf.getvalue()


def _make_xlsx_bytes() -> bytes:
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Predmer"
    ws.append(["Stavka", "Opis", "Jedinična cena"])
    ws.append([1, "Tehničke specifikacije pumpe", "10000.00"])
    buf = io.BytesIO()
    wb.save(buf)
    wb.close()
    return buf.getvalue()


@pytest.mark.unit
def test_safety_rejects_html_as_pdf_macros_and_oversized() -> None:
    with pytest.raises(UnsafeDocumentError, match="HTML"):
        detect_magic_type(b"<!DOCTYPE html><html>error</html>", ".pdf")
    with pytest.raises(UnsafeDocumentError, match="extension"):
        validate_safe_extension("tender.xlsm")
    with pytest.raises(UnsafeDocumentError, match="size"):
        validate_file_size(100, max_bytes=50)

    # Macro-bearing OOXML rejected
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("xl/vbaProject.bin", b"macro-payload")
    with pytest.raises(UnsafeDocumentError, match="Macro"):
        validate_zip_archive_safe(buf.getvalue())


@pytest.mark.unit
def test_docx_xlsx_txt_adapters_and_provenance() -> None:
    docx_res = DocxParserAdapter().parse(
        _make_minimal_docx("Uslovi za učešće: potreban ISO 9001 sertifikat i rok isporuke 30 radnih dana."),
        filename="spec.docx",
    )
    assert docx_res.status == "SUCCEEDED"
    reqs = extract_requirements_deterministic(docx_res)
    cats = {r.category for r in reqs}
    assert "eligibility_requirements" in cats
    assert "required_certificates" in cats
    assert "delivery_deadlines" in cats
    assert all(r.page_number == 1 for r in reqs)

    xlsx_res = XlsxParserAdapter().parse(_make_xlsx_bytes(), filename="predmer.xlsx")
    assert xlsx_res.status == "SUCCEEDED"
    assert xlsx_res.sheet_count == 1
    x_reqs = extract_requirements_deterministic(xlsx_res)
    assert any(r.category == "technical_specifications" and r.sheet_name == "Predmer" for r in x_reqs)

    txt_res = TxtParserAdapter().parse(
        "Услови плаћања: 45 дана.\nБанкарска гаранција за добро извршење посла.".encode("utf-8-sig"),
        filename="notes.txt",
    )
    assert txt_res.status == "SUCCEEDED"
    t_cats = {r.category for r in extract_requirements_deterministic(txt_res)}
    assert "payment_terms" in t_cats
    assert "guarantees" in t_cats


@pytest.mark.unit
def test_corrupt_pdf_ocr_and_legacy_doc_degrade_gracefully() -> None:
    bad_pdf = PdfParserAdapter().parse(b"%PDF-1.4\ncorrupt-bytes", filename="bad.pdf")
    assert bad_pdf.status == "FAILED"

    ocr_res = ScannedPdfOcrAdapter().parse(b"%PDF-1.4\n", filename="scan.pdf")
    assert ocr_res.status in {"OCR_UNAVAILABLE", "FAILED", "SUCCEEDED"}

    doc_res = DocLegacyAdapter().parse(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", filename="old.doc")
    assert doc_res.status in {"LEGACY_CONVERTER_UNAVAILABLE", "UNSUPPORTED"}
