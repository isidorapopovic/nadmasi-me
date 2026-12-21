"""Workstream D — Document-based Commercial MVP (independent of live portal ingestion).

Enables companies to:
- Upload tender documentation (PDF, DOCX, XLSX, TXT) safely
- Extract eligibility requirements (mandatory/optional/scoring/ambiguous)
- Generate required-document checklists
- Compare requirements against a company profile & identify disqualification risks
- Identify submission deadlines
- Ask citation-grounded questions directly over the uploaded document
- Export structured Tender Assessment Reports (JSON & Markdown)
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any

from procurement_intel.ai.pii_redactor import redact_serbian_pii
from procurement_intel.ai.rag_qa import (
    extract_eligibility_assessment,
    neutralize_prompt_injection,
)
from procurement_intel.documents.adapters import (
    DocxParserAdapter,
    PdfParserAdapter,
    TxtParserAdapter,
    XlsxParserAdapter,
)
from procurement_intel.documents.safety import (
    detect_magic_type,
    validate_file_size,
    validate_safe_extension,
    validate_zip_archive_safe,
)
from procurement_intel.pipeline.loader import normalize_text

_DATE_RE = re.compile(r"\b(\d{1,2}\.\d{1,2}\.\d{4}\.?|\d{4}-\d{2}-\d{2})\b")
_ISO_CERT_RE = re.compile(r"\bISO\s*\d{4,5}(?::\d{4})?\b", re.IGNORECASE)
_DEADLINE_KEYWORDS = (
    "rok za podno",
    "rok za dostavlj",
    "otvaranje ponuda",
    "krajnji rok",
    "submission deadline",
)

_CHECKLIST_RULES: list[tuple[str, str, re.Pattern[str]]] = [
    ("Obrazac ponude i struktura cene", "MANDATORY", re.compile(r"(obrazac ponude|struktur[ae] cen|predmer)", re.I)),
    ("Izjava o ispunjenosti kriterijuma (čl. 111 ZJN)", "MANDATORY", re.compile(r"(član 111|clan 111|uslov[ia] za učešće|isključenj)", re.I)),
    ("Bankarska garancija / sredstvo obezbeđenja", "MANDATORY", re.compile(r"(bankarsk[ae] garancij|sredstv[oa] obezbeđenj|menic[ae])", re.I)),
    ("Zahtevani ISO / kvalitet sertifikati", "MANDATORY", re.compile(r"(iso\s*\d{4,5}|sertifikat)", re.I)),
    ("Dokaz o finansijskom kapacitetu / prihodu", "MANDATORY", re.compile(r"(finansijsk[ia]|godišnji prihod|bonitet)", re.I)),
    ("Dokaz o tehničkom i kadrovskom kapacitetu / opremi", "MANDATORY", re.compile(r"(tehnički kapacitet|oprem[ae]|kadrov|licenc[ae])", re.I)),
    ("Model ugovora (potpisan / parafiran)", "MANDATORY", re.compile(r"(model ugovora|ugovorn[ia] uslov)", re.I)),
]


@dataclass(frozen=True)
class CompanyAssessmentProfile:
    company_name: str = ""
    certifications_held: list[str] = field(default_factory=list)
    cpv_prefixes: list[str] = field(default_factory=list)
    years_experience: int | None = None
    has_bank_guarantee_capacity: bool = True


def parse_uploaded_bytes(filename: str, data: bytes) -> tuple[str, str, int | None, list[dict[str, Any]]]:
    """Safely validate and extract text segments from uploaded tender documentation."""
    ext = validate_safe_extension(filename) or ".txt"
    validate_file_size(len(data))
    magic = detect_magic_type(data, extension=ext)
    if magic in {"docx", "xlsx", "zip"}:
        validate_zip_archive_safe(data)
    if ext == ".pdf":
        parsed = PdfParserAdapter().parse(data, filename=filename)
    elif ext == ".docx":
        parsed = DocxParserAdapter().parse(data, filename=filename)
    elif ext == ".xlsx":
        parsed = XlsxParserAdapter().parse(data, filename=filename)
    else:
        parsed = TxtParserAdapter().parse(data, filename=filename)

    segments = [
        {"page_number": s.page_number, "sheet_name": s.sheet_name, "text": s.text}
        for s in parsed.segments
        if s.text.strip()
    ]
    return parsed.full_text, parsed.status, parsed.page_count, segments


def assess_tender_document(
    *,
    filename: str,
    data: bytes,
    profile: CompanyAssessmentProfile | None = None,
) -> dict[str, Any]:
    """Run complete commercial tender assessment independently of live portal ingestion."""
    prof = profile or CompanyAssessmentProfile()
    doc_sha = hashlib.sha256(data).hexdigest()
    doc_id = f"upload-{doc_sha[:12]}"

    full_text, parse_status, page_count, segments = parse_uploaded_bytes(filename, data)
    pii_res = redact_serbian_pii(full_text)
    safe_text, inj_count = neutralize_prompt_injection(pii_res.redacted_text)
    norm_text = normalize_text(safe_text) or ""

    eligibility = extract_eligibility_assessment(safe_text, document_id=doc_id, page_number=1)

    # Generate required-document checklist
    checklist: list[dict[str, Any]] = []
    for label, priority, pat in _CHECKLIST_RULES:
        m = pat.search(safe_text) or pat.search(norm_text)
        if m:
            start = max(0, m.start() - 40)
            end = min(len(safe_text), m.end() + 100)
            checklist.append(
                {
                    "document_item": label,
                    "priority": priority,
                    "evidence_excerpt": safe_text[start:end].strip(),
                }
            )

    # Extract submission deadlines
    deadlines: list[dict[str, Any]] = []
    for seg in segments or [{"page_number": 1, "sheet_name": None, "text": safe_text}]:
        for line in seg["text"].splitlines():
            line_norm = normalize_text(line) or ""
            if any(kw in line_norm for kw in _DEADLINE_KEYWORDS):
                dates = _DATE_RE.findall(line)
                if dates:
                    deadlines.append(
                        {
                            "detected_dates": dates,
                            "page_number": seg["page_number"],
                            "excerpt": line.strip()[:240],
                        }
                    )

    # Compare against company profile & flag disqualification risks
    disqualification_risks: list[dict[str, Any]] = []
    required_isos = sorted({m.group(0).upper().replace("  ", " ") for m in _ISO_CERT_RE.finditer(safe_text)})
    held_norm = {c.upper().replace(" ", "") for c in prof.certifications_held}
    for iso in required_isos:
        if iso.replace(" ", "") not in held_norm:
            disqualification_risks.append(
                {
                    "risk_type": "MISSING_CERTIFICATION",
                    "severity": "HIGH",
                    "detail_sr": f"Dokumentacija pominje sertifikat {iso}, koji nije naveden u profilu kompanije.",
                }
            )

    if any("garancij" in item["document_item"].lower() for item in checklist) and not prof.has_bank_guarantee_capacity:
        disqualification_risks.append(
            {
                "risk_type": "BANK_GUARANTEE_REQUIRED",
                "severity": "HIGH",
                "detail_sr": "Dokumentacija zahteva bankarsku garanciju, a profil kompanije navodi da kapacitet nije spreman.",
            }
        )

    if not deadlines:
        disqualification_risks.append(
            {
                "risk_type": "DEADLINE_NOT_DETECTED",
                "severity": "MEDIUM",
                "detail_sr": "Rok za podnošenje ponuda nije automatski prepoznat — obavezna je ručna provera dokumenta.",
            }
        )

    return {
        "document_id": doc_id,
        "filename": filename,
        "document_sha256": doc_sha,
        "data_category": "USER_PROVIDED",
        "parse_status": parse_status,
        "page_count": page_count,
        "assessed_at_utc": datetime.now(tz=UTC).isoformat(),
        "company_profile": asdict(prof),
        "eligibility": eligibility,
        "required_document_checklist": checklist,
        "detected_deadlines": deadlines,
        "required_certifications_detected": required_isos,
        "disqualification_risks": disqualification_risks,
        "pii_redacted_count": pii_res.total_redacted,
        "injection_attempts_neutralized": inj_count,
        "human_review_required": True,
        "disclaimer_sr": (
            "Ovaj izveštaj predstavlja automatsku analizu priložene konkursne dokumentacije "
            "i ne predstavlja pravni savet. Obavezna je ljudska provera pre podnošenja ponude."
        ),
    }


def ask_uploaded_document(*, document_id: str, filename: str, text: str, question: str) -> dict[str, Any]:
    """Answer a question strictly grounded in the uploaded document text with citations."""
    pii_res = redact_serbian_pii(text)
    safe_text, inj_count = neutralize_prompt_injection(pii_res.redacted_text)
    q_tokens = [t for t in re.findall(r"[a-z0-9]+", normalize_text(question) or "") if len(t) >= 2]

    lines = [ln.strip() for ln in safe_text.splitlines() if ln.strip()]
    scored: list[tuple[int, int, str]] = []
    for idx, ln in enumerate(lines, start=1):
        ln_norm = normalize_text(ln) or ""
        score = sum(1 for qt in q_tokens if qt in ln_norm)
        if score > 0:
            scored.append((score, idx, ln))
    scored.sort(key=lambda x: x[0], reverse=True)

    notice = (
        "Odgovor je zasnovan isključivo na citiranim redovima priloženog dokumenta. "
        "Obavezna je ljudska provera originalnog teksta."
    )
    if not scored:
        return {
            "document_id": document_id,
            "filename": filename,
            "question": question,
            "abstained": True,
            "answer_sr": "Nema dovoljno dokaza u priloženom dokumentu za pouzdan odgovor.",
            "citations": [],
            "injection_attempts_neutralized": inj_count,
            "pii_redacted_count": pii_res.total_redacted,
            "human_review_notice": notice,
        }

    top = scored[:3]
    citations = [
        {
            "document_id": document_id,
            "line_number": line_no,
            "quoted_excerpt": snippet[:300],
        }
        for _sc, line_no, snippet in top
    ]
    return {
        "document_id": document_id,
        "filename": filename,
        "question": question,
        "abstained": False,
        "answer_sr": " ".join(f"[red {c['line_number']}] {c['quoted_excerpt']}" for c in citations),
        "citations": citations,
        "injection_attempts_neutralized": inj_count,
        "pii_redacted_count": pii_res.total_redacted,
        "human_review_notice": notice,
    }


def render_assessment_markdown(report: dict[str, Any]) -> str:
    """Export a commercial Tender Assessment Report as structured Markdown."""
    lines = [
        f"# Izveštaj o proceni konkursne dokumentacije — {report['filename']}",
        "",
        f"- **ID dokumenta:** `{report['document_id']}`",
        f"- **SHA-256:** `{report['document_sha256']}`",
        f"- **Kategorija podataka:** `{report['data_category']}`",
        f"- **Datum procene (UTC):** {report['assessed_at_utc']}",
        f"- **Kompanija:** {report['company_profile'].get('company_name') or 'Nije navedeno'}",
        "",
        "## 1. Rokovi za podnošenje",
    ]
    if report["detected_deadlines"]:
        for d in report["detected_deadlines"]:
            lines.append(f"- **{', '.join(d['detected_dates'])}** (str. {d['page_number'] or '?'}): {d['excerpt']}")
    else:
        lines.append("- *Rok nije automatski prepoznat — obavezna ručna provera.*")

    lines.extend(["", "## 2. Kontrolna lista obavezne dokumentacije"])
    for item in report["required_document_checklist"]:
        lines.append(f"- [ ] **{item['document_item']}** (`{item['priority']}`) — _{item['evidence_excerpt']}_")
    if not report["required_document_checklist"]:
        lines.append("- *Nisu automatski prepoznate standardne stavke — proveriti dokument ručno.*")

    lines.extend(["", "## 3. Rizici diskvalifikacije i neusklađenosti sa profilom"])
    for risk in report["disqualification_risks"]:
        lines.append(f"- **[{risk['severity']}] {risk['risk_type']}:** {risk['detail_sr']}")
    if not report["disqualification_risks"]:
        lines.append("- *Nisu detektovani očigledni rizici na osnovu unetog profila.*")

    lines.extend(["", "## 4. Napomena", f"> {report['disclaimer_sr']}"])
    return "\n".join(lines) + "\n"
