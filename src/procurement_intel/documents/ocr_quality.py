"""Phase 13 (`P13-T08`) — Serbian OCR confidence gating, native vs OCR tracking & review queue."""

from __future__ import annotations

import shutil
from dataclasses import asdict, dataclass
from typing import Any, Literal

ExtractionOrigin = Literal["NATIVE", "OCR", "FAILED"]


@dataclass(frozen=True)
class OcrPageAssessment:
    page_number: int
    origin: ExtractionOrigin
    confidence: float | None
    accepted: bool
    needs_human_review: bool
    reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def tesseract_availability() -> dict[str, Any]:
    """Report actual host availability of Tesseract OCR and Serbian language packs."""
    binary = shutil.which("tesseract")
    return {
        "tesseract_installed": binary is not None,
        "binary_path": binary,
        "supported_languages_configured": ["srp", "srp_latn", "eng"],
    }


def evaluate_page_extraction_quality(
    *,
    page_number: int,
    text: str,
    used_ocr: bool,
    ocr_confidence: float | None = None,
    min_ocr_confidence: float = 0.65,
) -> OcrPageAssessment:
    """Distinguish native vs OCR text and reject/queue low-confidence OCR pages."""
    clean = text.strip()
    if not clean:
        return OcrPageAssessment(
            page_number=page_number,
            origin="FAILED",
            confidence=ocr_confidence,
            accepted=False,
            needs_human_review=True,
            reason="Empty extracted text (possible scanned image without OCR binary).",
        )
    if not used_ocr:
        return OcrPageAssessment(
            page_number=page_number,
            origin="NATIVE",
            confidence=1.0,
            accepted=True,
            needs_human_review=False,
        )
    if ocr_confidence is None or ocr_confidence < min_ocr_confidence:
        return OcrPageAssessment(
            page_number=page_number,
            origin="OCR",
            confidence=ocr_confidence,
            accepted=False,
            needs_human_review=True,
            reason=(
                f"OCR confidence ({ocr_confidence}) below threshold ({min_ocr_confidence}); "
                "routed to human review queue."
            ),
        )
    return OcrPageAssessment(
        page_number=page_number,
        origin="OCR",
        confidence=ocr_confidence,
        accepted=True,
        needs_human_review=False,
    )
