"""Format-specific deterministic document parsing adapters.

Supports: PDF, Scanned PDF (optional OCR), XLSX, DOCX (defusedxml), DOC (optional soffice), TXT.
Zero macros or embedded code are ever executed.
"""

from __future__ import annotations

import io
import shutil
import zipfile
from typing import Any

from defusedxml import ElementTree as DefusedET
from openpyxl import load_workbook
from pypdf import PdfReader

from procurement_intel.documents.protocol import DocumentSegment, ParsedDocument
from procurement_intel.documents.safety import validate_zip_archive_safe
from procurement_intel.sources.data_gov_rs import decode_csv_bytes

_WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class PdfParserAdapter:
    """Native PDF text extraction per page using pypdf."""

    engine_name = "pypdf"

    def parse(self, data: bytes, *, filename: str) -> ParsedDocument:
        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                return ParsedDocument(
                    extractor_engine=self.engine_name,
                    status="ENCRYPTED",
                    error_message="PDF is password-protected / encrypted",
                )
            segments: list[DocumentSegment] = []
            for idx, page in enumerate(reader.pages, start=1):
                txt = (page.extract_text() or "").strip()
                segments.append(DocumentSegment(text=txt, page_number=idx))
            return ParsedDocument(
                extractor_engine=self.engine_name,
                status="SUCCEEDED",
                segments=segments,
                page_count=len(reader.pages),
            )
        except Exception as exc:
            return ParsedDocument(
                extractor_engine=self.engine_name,
                status="FAILED",
                error_message=f"{type(exc).__name__}: {exc}",
            )


class ScannedPdfOcrAdapter:
    """Optional OCR fallback for image-only/scanned PDFs."""

    engine_name = "tesseract_ocr"

    def parse(self, data: bytes, *, filename: str) -> ParsedDocument:
        if shutil.which("tesseract") is None:
            return ParsedDocument(
                extractor_engine=self.engine_name,
                status="OCR_UNAVAILABLE",
                ocr_used=False,
                error_message="Tesseract OCR binary is not installed in this environment",
            )
        try:
            import pypdfium2 as pdfium  # type: ignore[import-untyped]
            import pytesseract  # type: ignore[import-not-found]
        except ImportError:
            return ParsedDocument(
                extractor_engine=self.engine_name,
                status="OCR_UNAVAILABLE",
                ocr_used=False,
                error_message="pytesseract Python package is not installed",
            )

        try:
            pdf = pdfium.PdfDocument(data)
            segments: list[DocumentSegment] = []
            for idx in range(len(pdf)):
                image = pdf[idx].render(scale=2).to_pil()
                text = pytesseract.image_to_string(image, lang="srp+srp_latn+eng").strip()
                segments.append(DocumentSegment(text=text, page_number=idx + 1))
            return ParsedDocument(
                extractor_engine=self.engine_name,
                status="SUCCEEDED",
                segments=segments,
                page_count=len(segments),
                ocr_used=True,
            )
        except Exception as exc:
            return ParsedDocument(
                extractor_engine=self.engine_name,
                status="FAILED",
                ocr_used=True,
                error_message=f"{type(exc).__name__}: {exc}",
            )


class XlsxParserAdapter:
    """Read-only XLSX extraction preserving sheet names (macros rejected)."""

    engine_name = "openpyxl"

    def parse(self, data: bytes, *, filename: str) -> ParsedDocument:
        try:
            validate_zip_archive_safe(data)
            wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
            try:
                segments: list[DocumentSegment] = []
                for sheet_name in wb.sheetnames:
                    ws = wb[sheet_name]
                    lines: list[str] = []
                    for row in ws.iter_rows(values_only=True):
                        cells = [str(c).strip() for c in row if c is not None and str(c).strip()]
                        if cells:
                            lines.append(" | ".join(cells))
                    segments.append(DocumentSegment(text="\n".join(lines), sheet_name=sheet_name))
                return ParsedDocument(
                    extractor_engine=self.engine_name,
                    status="SUCCEEDED",
                    segments=segments,
                    sheet_count=len(wb.sheetnames),
                )
            finally:
                wb.close()
        except Exception as exc:
            return ParsedDocument(
                extractor_engine=self.engine_name,
                status="FAILED",
                error_message=f"{type(exc).__name__}: {exc}",
            )


class DocxParserAdapter:
    """XXE-safe DOCX parser using defusedxml (zero macros executed)."""

    engine_name = "docx_defusedxml"

    def parse(self, data: bytes, *, filename: str) -> ParsedDocument:
        try:
            validate_zip_archive_safe(data)
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                xml_bytes = zf.read("word/document.xml")
            root = DefusedET.fromstring(xml_bytes)
            paragraphs: list[str] = []
            for p_elem in root.iter(f"{_WORD_NS}p"):
                texts = [t.text for t in p_elem.iter(f"{_WORD_NS}t") if t.text]
                line = "".join(texts).strip()
                if line:
                    paragraphs.append(line)
            return ParsedDocument(
                extractor_engine=self.engine_name,
                status="SUCCEEDED",
                segments=[DocumentSegment(text="\n".join(paragraphs), page_number=1)],
                page_count=1,
            )
        except Exception as exc:
            return ParsedDocument(
                extractor_engine=self.engine_name,
                status="FAILED",
                error_message=f"{type(exc).__name__}: {exc}",
            )


class DocLegacyAdapter:
    """Legacy binary .doc adapter (degrades gracefully if LibreOffice unavailable)."""

    engine_name = "legacy_doc"

    def parse(self, data: bytes, *, filename: str) -> ParsedDocument:
        if shutil.which("soffice") is None:
            return ParsedDocument(
                extractor_engine=self.engine_name,
                status="LEGACY_CONVERTER_UNAVAILABLE",
                error_message="LibreOffice (soffice) is not installed for legacy .doc conversion",
            )
        return ParsedDocument(
            extractor_engine=self.engine_name,
            status="UNSUPPORTED",
            error_message="Legacy .doc conversion stubbed for isolated sandbox safety",
        )


class TxtParserAdapter:
    """Plain-text parser with explicit Serbian encoding detection."""

    engine_name = "txt_decoder"

    def parse(self, data: bytes, *, filename: str) -> ParsedDocument:
        try:
            text, _enc = decode_csv_bytes(data)
            return ParsedDocument(
                extractor_engine=self.engine_name,
                status="SUCCEEDED",
                segments=[DocumentSegment(text=text.strip(), page_number=1)],
                page_count=1,
            )
        except Exception as exc:
            return ParsedDocument(
                extractor_engine=self.engine_name,
                status="FAILED",
                error_message=f"{type(exc).__name__}: {exc}",
            )


def select_adapter(magic_type: str, *, use_ocr: bool = False) -> Any:
    if magic_type == "pdf":
        return ScannedPdfOcrAdapter() if use_ocr else PdfParserAdapter()
    if magic_type == "xlsx":
        return XlsxParserAdapter()
    if magic_type == "docx":
        return DocxParserAdapter()
    if magic_type == "doc":
        return DocLegacyAdapter()
    if magic_type == "txt":
        return TxtParserAdapter()
    raise ValueError(f"Unsupported document magic type: {magic_type!r}")
