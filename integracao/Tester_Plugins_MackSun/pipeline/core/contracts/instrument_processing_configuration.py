from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from core.contracts.database_config import DatabaseConfig
from core.contracts.errors import ValidationError
from core.contracts.ingestion_processing_config import IngestionProcessingConfig
from core.contracts.instrument_adapter_plugin_configuration import InstrumentAdapterPluginConfiguration
from core.contracts.partition_config import PartitionConfig
from core.contracts.product_export_configuration import ProductExportConfiguration
from core.contracts.publication_path_configuration import PublicationPathConfiguration


@dataclass(frozen=True, slots=True)
class InstrumentProcessingConfiguration:
    instrument_name: str
    status: str
    updated_at: datetime
    database: DatabaseConfig
    partitioning: PartitionConfig
    ingestion: IngestionProcessingConfig
    export: ProductExportConfiguration
    publication: PublicationPathConfiguration
    plugin: Optional[InstrumentAdapterPluginConfiguration] = None

    def __post_init__(self) -> None:
        if not str(self.instrument_name or "").strip():
            raise ValidationError("InstrumentConfig.instrument_name obrigatorio")

        if not str(self.status or "").strip():
            raise ValidationError("InstrumentConfig.status obrigatorio")

        if self.status not in {"active", "inactive"}:
            raise ValidationError("InstrumentConfig.status deve ser active ou inactive")

        if not isinstance(self.updated_at, datetime):
            raise ValidationError("InstrumentConfig.updated_at obrigatorio")
