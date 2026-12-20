"""Typed exception hierarchy per Project Constitution §5."""

from __future__ import annotations


class ProcurementIntelError(Exception):
    """Base exception for all platform errors."""


class ConfigurationError(ProcurementIntelError):
    """Raised when environment or runtime configuration is invalid."""


class StorageError(ProcurementIntelError):
    """Raised when raw artifact storage fails integrity or safety checks."""


class PathTraversalError(StorageError):
    """Raised when an untrusted path or identifier escapes the storage root."""


class ArtifactConflictError(StorageError):
    """Raised on attempt to overwrite an immutable raw artifact with different bytes."""


class TransientSourceError(ProcurementIntelError):
    """Transient network/HTTP failure eligible for retry with backoff."""


class RateLimitError(TransientSourceError):
    """Raised when a remote source signals HTTP 429 or throttling."""


class SchemaDriftError(ProcurementIntelError):
    """Raised when upstream payload structure diverges unexpectedly."""


class DataQualityError(ProcurementIntelError):
    """Raised when a batch breaches configured data quality thresholds."""


class PermanentParseError(ProcurementIntelError):
    """Raised when an individual record cannot be parsed/validated and must be quarantined."""


class RepositoryError(ProcurementIntelError):
    """Raised on database repository errors such as constraint violations."""
