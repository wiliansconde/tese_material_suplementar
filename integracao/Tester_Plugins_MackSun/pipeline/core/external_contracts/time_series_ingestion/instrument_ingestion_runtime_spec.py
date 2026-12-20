from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True, slots=True)
class InstrumentIngestionRuntimeSpec:
    instrument_name: str
    time_field: str
    native_resolutions_by_mode: Dict[str, str]

    scan_ignore_dirs: List[str]
    include_prefixes: List[str]
    include_suffixes: List[str]
    include_extensions: List[str]
    exclude_extensions: List[str]
    exclude_suffixes: List[str]

    processed_dir_name: str
    ignored_dir_name: str
    invalid_format_dir_name: str
