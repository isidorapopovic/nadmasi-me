"""Common document parser protocol and segment data structures."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Protocol

ExtractionStatus = Literal[
    "SUCCEEDED",
    "PARTIAL",
    "ENCRYPTED",
    "OCR_UNAVAILABLE",
    "LEGACY_CONVERTER_UNAVAILABLE",
    "UNSUPPORTED",
    "FAILED",
]


@dataclass(frozen=True)
class DocumentSegment:
    """Single page, sheet, or section preserving exact source location."""

    text: str
    page_number: int | None = None
    sheet_name: str | None = None


@dataclass(frozen=True)
class ParsedDocument:
    """Standardized output produced by every format-specific adapter."""

    extractor_engine: str
    status: ExtractionStatus
    segments: list[DocumentSegment] = field(default_factory=list)
    page_count: int | None = None
    sheet_count: int | None = None
    ocr_used: bool = False
    error_message: str | None = None

    @property
    def full_text(self) -> str:
        return "\n\n".join(s.text for s in self.segments if s.text)


class DocumentParserAdapter(Protocol):
    engine_name: str

    def parse(self, data: bytes, *, filename: str) -> ParsedDocument: ...
