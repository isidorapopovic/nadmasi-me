"""Phase 15 (`P15-T16`) — Lightweight reproducible experiment tracking registry (JSON + CSV)."""

from __future__ import annotations

import csv
import io
import json
import platform
import subprocess
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _current_git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return "unknown"


@dataclass(frozen=True)
class ExperimentRecord:
    experiment_id: str
    dataset_version: str
    model_id: str
    model_revision: str
    embedding_dimensions: int
    retrieval_config: dict[str, Any]
    chunking_config: dict[str, Any]
    reranking_config: dict[str, Any]
    random_seed: int
    git_commit: str
    runtime_env: str
    hardware: str
    metrics: dict[str, Any]
    elapsed_ms: float
    rss_mib: float
    peak_python_mib: float
    status: str
    failure_details: str | None = None
    recorded_at_utc: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ExperimentRegistry:
    """File-backed lightweight experiment registry (no external MLflow server required)."""

    def __init__(self, json_path: Path | str) -> None:
        self._json_path = Path(json_path)

    def _load(self) -> list[dict[str, Any]]:
        if not self._json_path.exists():
            return []
        raw = json.loads(self._json_path.read_text(encoding="utf-8"))
        return raw.get("experiments", []) if isinstance(raw, dict) else []

    def record(
        self,
        *,
        experiment_id: str,
        dataset_version: str,
        model_id: str,
        model_revision: str,
        embedding_dimensions: int,
        retrieval_config: dict[str, Any],
        chunking_config: dict[str, Any],
        reranking_config: dict[str, Any],
        metrics: dict[str, Any],
        elapsed_ms: float,
        rss_mib: float,
        peak_python_mib: float,
        status: str = "COMPLETED",
        failure_details: str | None = None,
        random_seed: int = 42,
    ) -> ExperimentRecord:
        rec = ExperimentRecord(
            experiment_id=experiment_id,
            dataset_version=dataset_version,
            model_id=model_id,
            model_revision=model_revision,
            embedding_dimensions=embedding_dimensions,
            retrieval_config=retrieval_config,
            chunking_config=chunking_config,
            reranking_config=reranking_config,
            random_seed=random_seed,
            git_commit=_current_git_commit(),
            runtime_env=f"Python {platform.python_version()} ({platform.system()})",
            hardware=platform.processor() or platform.machine(),
            metrics=metrics,
            elapsed_ms=round(elapsed_ms, 2),
            rss_mib=round(rss_mib, 2),
            peak_python_mib=round(peak_python_mib, 3),
            status=status,
            failure_details=failure_details,
            recorded_at_utc=datetime.now(tz=UTC).isoformat(),
        )
        items = self._load()
        items.append(rec.to_dict())
        self._json_path.parent.mkdir(parents=True, exist_ok=True)
        self._json_path.write_text(
            json.dumps({"schema_version": "1.0.0", "experiments": items}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return rec

    def export_csv(self, csv_path: Path | str | None = None) -> str:
        items = self._load()
        buf = io.StringIO()
        fields = [
            "experiment_id",
            "dataset_version",
            "model_id",
            "model_revision",
            "embedding_dimensions",
            "status",
            "elapsed_ms",
            "rss_mib",
            "peak_python_mib",
            "git_commit",
            "recorded_at_utc",
            "metrics_json",
        ]
        writer = csv.DictWriter(buf, fieldnames=fields)
        writer.writeheader()
        for it in items:
            row = {k: it.get(k) for k in fields if k != "metrics_json"}
            row["metrics_json"] = json.dumps(it.get("metrics", {}), ensure_ascii=False)
            writer.writerow(row)
        csv_text = buf.getvalue()
        if csv_path is not None:
            Path(csv_path).parent.mkdir(parents=True, exist_ok=True)
            Path(csv_path).write_text(csv_text, encoding="utf-8")
        return csv_text
