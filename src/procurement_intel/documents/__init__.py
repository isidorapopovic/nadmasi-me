from procurement_intel.documents.adapters import (
    DocLegacyAdapter,
    DocxParserAdapter,
    PdfParserAdapter,
    ScannedPdfOcrAdapter,
    TxtParserAdapter,
    XlsxParserAdapter,
    select_adapter,
)
from procurement_intel.documents.extractor import (
    REQUIREMENT_PATTERNS,
    ExtractedFieldMatch,
    detect_script,
    extract_requirements_deterministic,
)
from procurement_intel.documents.pipeline import DocumentProcessResult, process_document_bytes
from procurement_intel.documents.protocol import DocumentSegment, ParsedDocument
from procurement_intel.documents.safety import (
    UnsafeDocumentError,
    detect_magic_type,
    safe_document_path,
    validate_file_size,
    validate_safe_extension,
    validate_zip_archive_safe,
)

__all__ = [
    "DocLegacyAdapter",
    "DocumentProcessResult",
    "DocumentSegment",
    "DocxParserAdapter",
    "ExtractedFieldMatch",
    "ParsedDocument",
    "PdfParserAdapter",
    "REQUIREMENT_PATTERNS",
    "ScannedPdfOcrAdapter",
    "TxtParserAdapter",
    "UnsafeDocumentError",
    "XlsxParserAdapter",
    "detect_magic_type",
    "detect_script",
    "extract_requirements_deterministic",
    "process_document_bytes",
    "safe_document_path",
    "select_adapter",
    "validate_file_size",
    "validate_safe_extension",
    "validate_zip_archive_safe",
]
