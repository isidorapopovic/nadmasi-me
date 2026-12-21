"""Phase 15 (`P15-T01`, `P15-T02`) — Independent baseline verification & evaluation corpus audit."""

from __future__ import annotations

import importlib.util
import json
from collections import Counter
from pathlib import Path

import psycopg
from dotenv import dotenv_values


def main() -> None:
    cfg = dotenv_values(".env")
    dsn = (
        cfg.get("API_DATABASE_URL")
        or cfg.get("DATABASE_URL")
        or "postgresql://postgres:postgres@127.0.0.1:5432/procurement_intel"
    ).replace("+psycopg", "")

    with psycopg.connect(dsn) as conn:
        inv = {
            "tenders": conn.execute("SELECT count(*) FROM core.tenders").fetchone()[0],
            "notices": conn.execute("SELECT count(*) FROM core.tender_notices").fetchone()[0],
            "companies": conn.execute("SELECT count(*) FROM core.companies").fetchone()[0],
            "awards": conn.execute("SELECT count(*) FROM core.tender_awards").fetchone()[0],
            "contracts": conn.execute("SELECT count(*) FROM core.contracts").fetchone()[0],
            "documents": conn.execute("SELECT count(*) FROM core.tender_documents").fetchone()[0],
            "chunks": conn.execute("SELECT count(*) FROM core.document_chunks").fetchone()[0],
            "pgvector_installed": bool(
                conn.execute("SELECT count(*) FROM pg_extension WHERE extname = 'vector'").fetchone()[0]
            ),
            "pgvector_available": bool(
                conn.execute(
                    "SELECT count(*) FROM pg_available_extensions WHERE name = 'vector'"
                ).fetchone()[0]
            ),
        }
        doc_rows = conn.execute(
            "SELECT id::text, source_natural_id, tender_id::text, original_filename FROM core.tender_documents"
        ).fetchall()
        doc_ids = {r[0] for r in doc_rows}
        doc_nat_ids = {str(r[1]) for r in doc_rows if r[1]}

    eval_files = {}
    for p in (Path("data/eval/annotations.json"), Path("data/eval/serbian_procurement_eval_template.json")):
        if not p.exists():
            continue
        raw = json.loads(p.read_text(encoding="utf-8"))
        anns = raw.get("annotations", raw.get("questions", [])) if isinstance(raw, dict) else raw
        if not isinstance(anns, list):
            continue
        valid_uuid_refs = sum(1 for a in anns if str(a.get("document_id", "")) in doc_ids)
        valid_nat_refs = sum(1 for a in anns if str(a.get("document_id", "")) in doc_nat_ids)
        eval_files[str(p)] = {
            "total_records": len(anns),
            "unique_questions": len({str(a.get("question", "")).strip().lower() for a in anns}),
            "duplicate_questions": len(anns) - len({str(a.get("question", "")).strip().lower() for a in anns}),
            "unique_documents_referenced": len({str(a.get("document_id", "")) for a in anns}),
            "valid_db_uuid_refs": valid_uuid_refs,
            "valid_db_natural_id_refs": valid_nat_refs,
            "human_approved": sum(1 for a in anns if a.get("human_approved")),
            "with_expected_answer": sum(1 for a in anns if str(a.get("expected_answer", "")).strip()),
            "with_evidence_quotation": sum(1 for a in anns if str(a.get("evidence_quotation", "")).strip()),
            "should_abstain_count": sum(1 for a in anns if a.get("should_abstain")),
            "scripts": dict(Counter(a.get("script", "unknown") for a in anns)),
            "sample_keys": sorted(list(anns[0].keys())) if anns else [],
        }

    ml_pkgs = {
        pkg: importlib.util.find_spec(pkg) is not None
        for pkg in (
            "sentence_transformers",
            "transformers",
            "torch",
            "onnxruntime",
            "fastembed",
            "sklearn",
            "numpy",
            "psutil",
        )
    }

    report = {
        "db_inventory": inv,
        "eval_files": eval_files,
        "ml_packages_installed": ml_pkgs,
    }
    Path("docs/evidence/P15-baseline-audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
