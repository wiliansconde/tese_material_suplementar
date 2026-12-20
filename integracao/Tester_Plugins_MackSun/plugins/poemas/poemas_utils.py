from __future__ import annotations

from datetime import datetime
from pathlib import Path
import os
import uuid
import tempfile
from typing import Any, Dict, List


def format_float_4(value: float) -> str:
    return f"{float(value):.4f}"


def format_legacy_filepath(file_full_path: str, instrument_name: str) -> str:
    full = str(Path(file_full_path).resolve())
    full_norm = full.replace("\\", "/").strip()

    marker = "/data/"
    if marker not in full_norm:
        raise ValueError(
            "path absoluto fora do contrato esperado. "
            f"file_full_path={full}"
        )

    rel = full_norm.split(marker, 1)[1].strip("/")
    parts = [p for p in rel.split("/") if p]

    if not parts:
        raise ValueError(
            "path relativo vazio apos remocao do prefixo /data/. "
            f"file_full_path={full}"
        )

    inst_upper = str(instrument_name or "").strip().upper()

    if parts and parts[0].upper() == inst_upper:
        parts = parts[1:]

    if parts and parts[0].upper() == "INBOX":
        parts = parts[1:]

    if not parts:
        raise ValueError(
            "path legado vazio apos normalizacao. "
            f"instrument_name={instrument_name} file_full_path={full}"
        )

    return "\\".join(parts)


def get_specialist_tmp_dir(instrument: str) -> str:
    root = os.getenv("CRAAM_SPECIALIST_TMP_ROOT") or tempfile.gettempdir()
    path = Path(root) / "craam_specialist" / str(instrument).lower()
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


def new_temp_basename() -> str:
    return f"tmp_{uuid.uuid4().hex}"


def extract_target_date_from_records(records: List[Dict[str, Any]]) -> datetime:
    if not records:
        raise ValueError("records vazio")

    dt = records[0].get("UTC_TIME")
    if not isinstance(dt, datetime):
        raise ValueError("records[0].UTC_TIME invalido")

    return datetime(dt.year, dt.month, dt.day)