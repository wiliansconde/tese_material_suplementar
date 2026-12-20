from dataclasses import dataclass
from typing import List

from core.contracts.errors import ValidationError


@dataclass(frozen=True, slots=True)
class DiscoveryFileScanConfig:
    scan_ignore_dirs: List[str]
    include_prefixes: List[str]
    include_suffixes: List[str]
    include_extensions: List[str]
    exclude_extensions: List[str]
    exclude_suffixes: List[str]
    processed_dir_name: str
    ignored_dir_name: str
    invalid_format_dir_name: str

    def __post_init__(self) -> None:
        if not self.processed_dir_name:
            raise ValidationError("FileDiscoveryConfig.processed_dir_name obrigatorio")
        if not self.ignored_dir_name:
            raise ValidationError("FileDiscoveryConfig.ignored_dir_name obrigatorio")
        if not self.invalid_format_dir_name:
            raise ValidationError("FileDiscoveryConfig.invalid_format_dir_name obrigatorio")