from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Tuple

import numpy as np
#XX

def read_and_decode_poemas_file(file_full_path: str) -> Tuple[Dict[str, Any], Any]:
    path = Path(file_full_path)
    file_type = _detect_poemas_file_type(path.suffix)
    year, month, day = _extract_date_from_filename(path.name)

    with open(path, "rb") as f:
        header_primary, header_secondary = _read_binary_headers(f, file_type)
        date_text = f"{year}-{month}-{day}"
        header = _build_poemas_header(header_primary, header_secondary, file_type, date_text)
        data = _read_binary_payload(f, header_primary, file_type, year, month, day)

    return header, data


def _detect_poemas_file_type(suffix: str) -> int:
    s = suffix.lstrip(".").upper()
    if s == "BRT":
        return 1
    if s == "HKD":
        return 2
    return 0


def _extract_date_from_filename(file_name: str):
    base = file_name.split(".")[0]
    parts = base.split("_")
    if len(parts) < 2:
        raise ValueError("nome de arquivo POEMAS invalido")

    year = "20" + parts[1][:2]
    month = parts[1][2:4]
    day = parts[1][4:6]

    return year, month, day


def _read_binary_headers(f, file_type: int):
    primary = np.fromfile(f, dtype=np.uint32, count=3)
    if file_type < 2:
        secondary = np.fromfile(f, dtype=np.float32, count=4)
    else:
        secondary = np.fromfile(f, dtype=np.float32, count=2)
    return primary, secondary


def _build_poemas_header(hdr1, hdr2, file_type: int, date_text: str) -> Dict[str, Any]:
    if file_type < 2:
        return {
            "Auxiliary_obs": {
                "DATE": date_text,
                "NREC": int(hdr1[1]),
                "NFREQ": int(hdr1[2]),
                "FREQS": hdr2[0:2],
                "TBMIN": float(hdr2[2]) if len(hdr2) > 2 else 0.0,
                "TBMAX": float(hdr2[3]) if len(hdr2) > 3 else 0.0,
            },
            "ID": int(hdr1[0]),
        }

    return {
        "Auxiliary_hkd": {
            "DATE": date_text,
            "NREC": int(hdr1[1]),
            "NFREQ": int(hdr1[2]),
            "FREQS": hdr2[0:2],
        },
        "ID": int(hdr1[0]),
    }


def _read_binary_payload(f, hdr1, file_type: int, year: str, month: str, day: str):
    if file_type == 0:
        dtype = np.dtype(
            [("time", "u4"), ("ele", "f4"), ("azi", "f4"), ("tb", "f4", (4, 100))]
        )
    elif file_type == 1:
        dtype = np.dtype(
            [("time", "u4"), ("tb", "f4", (4)), ("ele", "f4"), ("azi", "f4")]
        )
    elif file_type == 2:
        dtype = np.dtype(
            [
                ("time", "u4"),
                ("tenv", "f4"),
                ("trec", "f4", (2)),
                ("srec", "f4", (2)),
                ("press", "f4"),
                ("rain", "u4"),
                ("junk", "f4"),
            ]
        )
    else:
        raise ValueError("tipo de arquivo POEMAS desconhecido")

    data = np.fromfile(f, dtype=dtype)

    days_offset = (datetime(int(year), int(month), int(day)) - datetime(2001, 1, 1)).days
    data["time"] = (data["time"] - days_offset * 86400) * 1000

    return data
