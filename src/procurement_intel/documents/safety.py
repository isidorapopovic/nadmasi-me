"""Untrusted document security guards: magic bytes, size caps, zip-bomb & traversal checks."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from procurement_intel.errors import PathTraversalError, StorageError

MAX_DOCUMENT_BYTES_DEFAULT = 50 * 1024 * 1024  # 50 MB
MAX_ZIP_UNCOMPRESSED_BYTES = 150 * 1024 * 1024  # 150 MB
MAX_ZIP_RATIO = 100.0

DISALLOWED_EXTENSIONS = frozenset({".exe", ".bat", ".cmd", ".ps1", ".js", ".docm", ".xlsm", ".vbs"})


class UnsafeDocumentError(StorageError):
    """Raised when an untrusted document fails safety checks."""


def validate_safe_extension(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext in DISALLOWED_EXTENSIONS:
        raise UnsafeDocumentError(f"Disallowed macro/executable extension: {ext!r}")
    return ext


def validate_file_size(byte_size: int, *, max_bytes: int = MAX_DOCUMENT_BYTES_DEFAULT) -> None:
    if byte_size > max_bytes:
        raise UnsafeDocumentError(f"Document size {byte_size} exceeds cap {max_bytes}")


def detect_magic_type(data: bytes, extension: str = "") -> str:
    """Sniff document format from magic bytes; reject HTML disguised as PDF/Office."""
    head = data[:512].lstrip()
    head_lower = head.lower()
    if head_lower.startswith((b"<!doctype html", b"<html", b"<?xml version=\"1.0\"?><html")):
        raise UnsafeDocumentError("HTML content rejected (possible error/login page)")
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"PK\x03\x04"):
        ext = extension.lower()
        if ext == ".xlsx":
            return "xlsx"
        if ext == ".docx":
            return "docx"
        return "zip"
    if data.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        return "doc"
    if extension.lower() == ".txt":
        return "txt"
    raise UnsafeDocumentError(f"Unsupported or unrecognized magic bytes for extension {extension!r}")


def validate_zip_archive_safe(
    data: bytes,
    *,
    max_uncompressed_bytes: int = MAX_ZIP_UNCOMPRESSED_BYTES,
    max_ratio: float = MAX_ZIP_RATIO,
) -> None:
    """Guard OOXML (.docx/.xlsx) and ZIP files against zip bombs and macro entries."""
    compressed_size = max(1, len(data))
    total_uncompressed = 0
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            for info in zf.infolist():
                if info.filename.lower().endswith("vbaproject.bin"):
                    raise UnsafeDocumentError("Macro-bearing Office document (vbaProject.bin) rejected")
                if ".." in info.filename or info.filename.startswith(("/", "\\")):
                    raise PathTraversalError(f"Unsafe entry path inside archive: {info.filename!r}")
                total_uncompressed += info.file_size
                if total_uncompressed > max_uncompressed_bytes:
                    raise UnsafeDocumentError("Archive exceeds max uncompressed size (zip bomb guard)")
            if (total_uncompressed / compressed_size) > max_ratio:
                raise UnsafeDocumentError("Archive compression ratio exceeds safe threshold")
    except zipfile.BadZipFile as exc:
        raise UnsafeDocumentError(f"Corrupted ZIP/OOXML archive: {exc}") from exc


def safe_document_path(base_dir: Path, content_sha256: str, extension: str) -> Path:
    """Return a contained SHA-256-derived path preventing filename traversal."""
    root = base_dir.resolve()
    ext = validate_safe_extension(f"file{extension}") or ".bin"
    candidate = (root / content_sha256[:2] / f"{content_sha256}{ext}").resolve()
    if not candidate.is_relative_to(root):
        raise PathTraversalError("Resolved document path escapes storage root")
    return candidate
