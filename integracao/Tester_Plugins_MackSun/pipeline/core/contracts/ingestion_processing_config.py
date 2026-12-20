from dataclasses import dataclass
from typing import Dict

from core.contracts.discovery_file_scan_config import DiscoveryFileScanConfig
from core.contracts.errors import ValidationError


@dataclass(frozen=True, slots=True)
class IngestionProcessingConfig:
    time_field: str
    native_resolutions_by_mode: Dict[str, str]
    file_discovery: DiscoveryFileScanConfig

    def __post_init__(self) -> None:
        if not str(self.time_field or "").strip():
            raise ValidationError("IngestionConfig.time_field obrigatorio")

        if not isinstance(self.native_resolutions_by_mode, dict) or not self.native_resolutions_by_mode:
            raise ValidationError("IngestionConfig.native_resolutions_by_mode nao pode ser vazio")

        for k, v in self.native_resolutions_by_mode.items():
            if not str(k or "").strip() or not str(v or "").strip():
                raise ValidationError("IngestionConfig.native_resolutions_by_mode invalido")

        if not isinstance(self.file_discovery, DiscoveryFileScanConfig):
            raise ValidationError("IngestionConfig.file_discovery invalido")
