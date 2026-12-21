"""Phase 14 (`P14-T03`, `P14-T04`, `P14-T05`) — Multi-document bundles, layout-aware parsing & semantic chunking."""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from html import unescape
from typing import Any, Literal

from procurement_intel.pipeline.loader import normalize_text

BundleDocCategory = Literal[
    "MAIN_TENDER_NOTICE",
    "INSTRUCTIONS_TO_BIDDERS",
    "ELIGIBILITY_CRITERIA",
    "TECHNICAL_SPECIFICATIONS",
    "FINANCIAL_REQUIREMENTS",
    "PRICING_SCHEDULE",
    "DRAFT_CONTRACT",
    "MANDATORY_FORMS",
    "ANNEX",
    "CLARIFICATION",
    "AMENDMENT",
]

_CATEGORY_RULES: list[tuple[BundleDocCategory, re.Pattern[str]]] = [
    ("AMENDMENT", re.compile(r"(izmen[ae]|ispravk[ae]|corrigendum|amendment|aneks)", re.I)),
    ("CLARIFICATION", re.compile(r"(pojašnjenj|pojasnjenj|pitanj[ae] i odgovor|clarification)", re.I)),
    ("PRICING_SCHEDULE", re.compile(r"(predmer|struktur[ae] cen|obrasca ponude|bill of quantities|price schedule)", re.I)),
    ("DRAFT_CONTRACT", re.compile(r"(model ugovora|draft contract|ugovor o javnoj nabavci)", re.I)),
    ("TECHNICAL_SPECIFICATIONS", re.compile(r"(tehničk[ae] specifikacij|tehnick[ae] specifikacij|technical specification)", re.I)),
    ("ELIGIBILITY_CRITERIA", re.compile(r"(kriterijumi za kvalitativni izbor|uslovi za učešće|eligibility|član 111)", re.I)),
    ("FINANCIAL_REQUIREMENTS", re.compile(r"(finansijsk[ia]|godišnji prihod|bankarsk[ae] garancij)", re.I)),
    ("MANDATORY_FORMS", re.compile(r"(obrazac|izjava o ispunjenosti|formular)", re.I)),
    ("ANNEX", re.compile(r"(prilog|annex|appendix)", re.I)),
    ("INSTRUCTIONS_TO_BIDDERS", re.compile(r"(uputstvo[\s_]+ponu(?:đ|dj|d)a[čc]|konkursna[\s_]+dokumentacija|instructions[\s_]+to[\s_]+bidders)", re.I)),
]

_HEADING_RE = re.compile(r"^(?:#{1,4}\s+|(?:\d+(?:\.\d+)*\.?\s+)|(?:Član\s+\d+)|(?:Section\s+\d+))(.+)$", re.I)
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_HTML_TR_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.I | re.S)
_HTML_TD_RE = re.compile(r"<t[dh][^>]*>(.*?)</t[dh]>", re.I | re.S)


def classify_bundle_document(filename: str, text_preview: str = "") -> BundleDocCategory:
    combined = f"{filename} {text_preview[:1500]}"
    for cat, pat in _CATEGORY_RULES:
        if pat.search(combined):
            return cat
    return "MAIN_TENDER_NOTICE"


@dataclass(frozen=True)
class LayoutElement:
    element_type: Literal["HEADING", "PARAGRAPH", "LIST_ITEM", "TABLE_ROW", "FOOTNOTE"]
    section_heading: str
    structural_locator: str  # e.g. "page:2", "section:3.1", "table:1:row:2"
    text_raw: str
    page_number: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def parse_layout_aware(
    text: str,
    *,
    content_format: str = "txt",  # "pdf" | "docx" | "xlsx" | "html" | "xml" | "txt"
    page_number: int | None = None,
) -> list[LayoutElement]:
    """Parse headings, numbered sections, lists, tables & paragraphs preserving structural locators.

    Never invents PDF page numbers for XML/HTML documents — uses `section:*` and `table:*` locators.
    """
    elements: list[LayoutElement] = []
    current_heading = "Opšti deo"
    is_paginated = content_format in {"pdf"}

    if content_format == "html" and "<table" in text.lower():
        table_idx = 0
        for row_idx, tr_match in enumerate(_HTML_TR_RE.finditer(text), start=1):
            cells = [
                " ".join(unescape(_HTML_TAG_RE.sub(" ", td.group(1))).split())
                for td in _HTML_TD_RE.finditer(tr_match.group(1))
            ]
            row_text = " | ".join(c for c in cells if c)
            if row_text:
                table_idx = max(1, table_idx)
                elements.append(
                    LayoutElement(
                        element_type="TABLE_ROW",
                        section_heading=current_heading,
                        structural_locator=f"table:{table_idx}:row:{row_idx}",
                        text_raw=row_text,
                        page_number=None,
                    )
                )

    clean_text = unescape(_HTML_TAG_RE.sub("\n", text)) if content_format in {"html", "xml"} else text
    sec_counter = 0
    for raw_line in clean_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if _HEADING_RE.match(line) and len(line) <= 140:
            sec_counter += 1
            current_heading = line.lstrip("# ").strip()
            loc = f"page:{page_number}" if (is_paginated and page_number) else f"section:{sec_counter}"
            elements.append(
                LayoutElement(
                    element_type="HEADING",
                    section_heading=current_heading,
                    structural_locator=loc,
                    text_raw=current_heading,
                    page_number=page_number if is_paginated else None,
                )
            )
        elif "|" in line and line.count("|") >= 2:
            elements.append(
                LayoutElement(
                    element_type="TABLE_ROW",
                    section_heading=current_heading,
                    structural_locator=f"table:1:sec:{sec_counter}",
                    text_raw=line,
                    page_number=page_number if is_paginated else None,
                )
            )
        elif line.startswith(("-", "*", "•", "–")):
            loc = f"page:{page_number}" if (is_paginated and page_number) else f"section:{sec_counter}"
            elements.append(
                LayoutElement(
                    element_type="LIST_ITEM",
                    section_heading=current_heading,
                    structural_locator=loc,
                    text_raw=line,
                    page_number=page_number if is_paginated else None,
                )
            )
        else:
            loc = f"page:{page_number}" if (is_paginated and page_number) else f"section:{max(1, sec_counter)}"
            elements.append(
                LayoutElement(
                    element_type="PARAGRAPH",
                    section_heading=current_heading,
                    structural_locator=loc,
                    text_raw=line,
                    page_number=page_number if is_paginated else None,
                )
            )
    return elements


@dataclass(frozen=True)
class SemanticChunk:
    chunk_id: str
    document_id: str
    document_version: int
    procedure_id: str
    document_category: str
    section_heading: str
    structural_locator: str
    page_number: int | None
    text_raw: str
    text_normalized: str
    content_sha256: str
    language_code: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def chunk_layout_elements(
    elements: list[LayoutElement],
    *,
    document_id: str,
    procedure_id: str,
    document_category: str,
    document_version: int = 1,
    max_chars: int = 750,
    language_code: str = "sr",
) -> list[SemanticChunk]:
    """Procurement-aware semantic chunking preserving section/heading/table boundaries."""
    chunks: list[SemanticChunk] = []
    buf: list[str] = []
    buf_heading = "Opšti deo"
    buf_locator = "section:1"
    buf_page: int | None = None

    def _flush() -> None:
        if not buf:
            return
        combined = "\n".join(buf).strip()
        if not combined:
            return
        sha = hashlib.sha256(combined.encode("utf-8")).hexdigest()
        cid = f"{document_id}:v{document_version}:c{len(chunks):04d}:{sha[:8]}"
        chunks.append(
            SemanticChunk(
                chunk_id=cid,
                document_id=document_id,
                document_version=document_version,
                procedure_id=procedure_id,
                document_category=document_category,
                section_heading=buf_heading,
                structural_locator=buf_locator,
                page_number=buf_page,
                text_raw=combined,
                text_normalized=normalize_text(combined) or "",
                content_sha256=sha,
                language_code=language_code,
            )
        )
        buf.clear()

    for el in elements:
        # Always split on new section headings or when buffer exceeds max_chars
        cur_len = sum(len(x) for x in buf)
        if el.element_type == "HEADING" and buf:
            _flush()
        elif cur_len + len(el.text_raw) > max_chars and buf:
            _flush()

        if not buf:
            buf_heading = el.section_heading
            buf_locator = el.structural_locator
            buf_page = el.page_number
        buf.append(el.text_raw)

    _flush()
    return chunks


@dataclass
class BundleDocument:
    document_id: str
    filename: str
    document_category: BundleDocCategory
    version_number: int
    content_sha256: str
    content_format: str
    elements: list[LayoutElement] = field(default_factory=list)
    chunks: list[SemanticChunk] = field(default_factory=list)


@dataclass
class ProcurementBundle:
    bundle_id: str
    procedure_id: str
    documents: list[BundleDocument] = field(default_factory=list)

    def add_document(
        self,
        *,
        document_id: str,
        filename: str,
        text: str,
        content_format: str = "txt",
        version_number: int = 1,
        page_number: int | None = None,
    ) -> BundleDocument:
        """Add a document strictly bound to `self.procedure_id` (never merged by filename alone)."""
        cat = classify_bundle_document(filename, text)
        elements = parse_layout_aware(text, content_format=content_format, page_number=page_number)
        chunks = chunk_layout_elements(
            elements,
            document_id=document_id,
            procedure_id=self.procedure_id,
            document_category=cat,
            document_version=version_number,
        )
        doc = BundleDocument(
            document_id=document_id,
            filename=filename,
            document_category=cat,
            version_number=version_number,
            content_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
            content_format=content_format,
            elements=elements,
            chunks=chunks,
        )
        self.documents.append(doc)
        return doc
