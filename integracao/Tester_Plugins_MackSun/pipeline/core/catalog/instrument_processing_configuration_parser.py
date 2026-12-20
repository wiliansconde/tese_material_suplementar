# path: core/catalog/instrument_processing_configuration_parser.py

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from core.contracts.database_config import DatabaseConfig
from core.contracts.database_connection_config import DatabaseConnectionConfig
from core.contracts.discovery_file_scan_config import DiscoveryFileScanConfig
from core.contracts.errors import ValidationError
from core.contracts.ingestion_processing_config import IngestionProcessingConfig
from core.contracts.instrument_adapter_plugin_configuration import InstrumentAdapterPluginConfiguration
from core.contracts.instrument_processing_configuration import InstrumentProcessingConfiguration
from core.contracts.partition_config import PartitionConfig
from core.contracts.product_export_configuration import (
    ProductExportConfiguration,
    ExportRawSourceDefinition,
    ExportProductDefinition,
    ExportTaskDefinition,
)
from core.contracts.publication_path_configuration import PublicationPathConfiguration


class InstrumentProcessingConfigurationParser:
    DEFAULT_MODE = "DEFAULT"

    @classmethod
    def parse(cls, raw: Dict[str, Any]) -> InstrumentProcessingConfiguration:
        if not isinstance(raw, dict):
            raise ValidationError("InstrumentProcessingConfigurationParser.parse exige dict")

        instrument_name = cls._as_str(raw.get("instrument") or raw.get("_id"), "instrument")
        status = cls._as_str(raw.get("status"), "status")
        updated_at = cls._as_dt(raw.get("updated_at"), "updated_at")

        database = cls._parse_database(cls._require_dict(raw, "database"))
        partitioning = cls._parse_partitioning(cls._require_dict(raw, "partitioning"))
        ingestion = cls._parse_ingestion(cls._require_dict(raw, "ingestion"))
        export = cls._parse_export(cls._require_dict(raw, "export"))
        publication = cls._parse_publication(cls._require_dict(raw, "publication"))

        plugin_raw = raw.get("plugin")
        plugin: Optional[InstrumentAdapterPluginConfiguration] = None
        if plugin_raw is not None:
            if not isinstance(plugin_raw, dict):
                raise ValidationError("campo plugin deve ser dict quando presente")
            plugin = cls._parse_plugin(plugin_raw)

        return InstrumentProcessingConfiguration(
            instrument_name=instrument_name,
            status=status,
            updated_at=updated_at,
            database=database,
            partitioning=partitioning,
            ingestion=ingestion,
            export=export,
            publication=publication,
            plugin=plugin,
        )

    @staticmethod
    def _require_dict(raw: Dict[str, Any], key: str) -> Dict[str, Any]:
        if not isinstance(raw, dict):
            raise ValidationError("objeto raiz invalido")
        val = raw.get(key)
        if not isinstance(val, dict):
            raise ValidationError(f"campo {key} deve ser dict")
        return val

    @staticmethod
    def _as_str(v: Any, field: str) -> str:
        s = str(v or "").strip()
        if not s:
            raise ValidationError(f"campo {field} obrigatorio")
        return s

    @staticmethod
    def _as_opt_str(v: Any) -> str:
        return str(v or "").strip()

    @staticmethod
    def _as_int(v: Any, field: str) -> int:
        if v is None:
            raise ValidationError(f"campo {field} obrigatorio")
        if isinstance(v, bool):
            raise ValidationError(f"campo {field} deve ser int")
        try:
            return int(v)
        except Exception as e:
            raise ValidationError(f"campo {field} invalido para int") from e

    @staticmethod
    def _as_dt(v: Any, field: str) -> datetime:
        if isinstance(v, datetime):
            return v
        s = str(v or "").strip()
        if not s:
            raise ValidationError(f"campo {field} obrigatorio")
        try:
            return datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception as e:
            raise ValidationError(f"campo {field} invalido") from e

    @staticmethod
    def _as_list_str(v: Any) -> List[str]:
        if v is None:
            return []
        if not isinstance(v, list):
            return []
        out: List[str] = []
        for item in v:
            s = str(item or "").strip()
            if s:
                out.append(s)
        return out

    @classmethod
    def _parse_database(cls, raw: Dict[str, Any]) -> DatabaseConfig:
        db_name = cls._as_str(raw.get("db_name"), "database.db_name")
        conn_raw = cls._require_dict(raw, "connection")

        host = cls._as_str(conn_raw.get("host"), "database.connection.host")
        port = cls._as_int(conn_raw.get("port"), "database.connection.port")

        params = conn_raw.get("params")
        if params is None:
            params = {}
        if not isinstance(params, dict):
            params = {}

        auth_source = cls._as_opt_str(params.get("authSource") or params.get("auth_source") or "admin")
        options = cls._as_opt_str(conn_raw.get("options"))

        return DatabaseConfig(
            db_name=db_name,
            connection=DatabaseConnectionConfig(
                host=host,
                port=port,
                auth_source=auth_source,
                options=options,
            ),
        )

    @classmethod
    def _parse_partitioning(cls, raw: Dict[str, Any]) -> PartitionConfig:
        return PartitionConfig(
            target_docs_per_collection=cls._as_int(
                raw.get("target_docs_per_collection"),
                "partition.target_docs_per_collection",
            ),
            sun_hours_per_day=cls._as_int(
                raw.get("sun_hours_per_day"),
                "partition.sun_hours_per_day",
            ),
        )

    @classmethod
    def _parse_ingestion(cls, raw: Dict[str, Any]) -> IngestionProcessingConfig:
        time_field = cls._as_str(raw.get("time_field"), "ingestion.time_field")

        native_resolutions_by_mode: Dict[str, str] = {}

        native_resolution = raw.get("native_resolution")
        if native_resolution:
            native_resolutions_by_mode[cls.DEFAULT_MODE] = cls._as_str(
                native_resolution,
                "ingestion.native_resolution",
            )

        modes = raw.get("native_resolution_modes")
        if isinstance(modes, dict):
            for k, v in modes.items():
                kk = str(k or "").strip()
                vv = str(v or "").strip()
                if kk and vv:
                    native_resolutions_by_mode[kk] = vv

        if not native_resolutions_by_mode:
            raise ValidationError("IngestionProcessingConfig.native_resolutions_by_mode nao pode ser vazio")

        fd_raw = cls._require_dict(raw, "file_discovery")
        file_discovery = DiscoveryFileScanConfig(
            scan_ignore_dirs=cls._as_list_str(fd_raw.get("scan_ignore_dirs")),
            include_prefixes=cls._as_list_str(fd_raw.get("include_prefixes")),
            include_suffixes=cls._as_list_str(fd_raw.get("include_suffixes")),
            include_extensions=cls._as_list_str(fd_raw.get("include_extensions")),
            exclude_extensions=cls._as_list_str(fd_raw.get("exclude_extensions")),
            exclude_suffixes=cls._as_list_str(fd_raw.get("exclude_suffixes")),
            processed_dir_name=cls._as_str(
                fd_raw.get("processed_dir_name"),
                "ingestion.file_discovery.processed_dir_name",
            ),
            ignored_dir_name=cls._as_str(
                fd_raw.get("ignored_dir_name"),
                "ingestion.file_discovery.ignored_dir_name",
            ),
            invalid_format_dir_name=cls._as_str(
                fd_raw.get("invalid_format_dir_name"),
                "ingestion.file_discovery.invalid_format_dir_name",
            ),
        )

        return IngestionProcessingConfig(
            time_field=time_field,
            native_resolutions_by_mode=native_resolutions_by_mode,
            file_discovery=file_discovery,
        )

    @classmethod
    def _parse_export(cls, raw: Dict[str, Any]) -> ProductExportConfiguration:
        raw_sources_raw = raw.get("raw_sources")
        products_raw = raw.get("products")

        if not isinstance(raw_sources_raw, list):
            raise ValidationError("export.raw_sources obrigatorio e deve ser lista")
        if not isinstance(products_raw, list):
            raise ValidationError("export.products obrigatorio e deve ser lista")

        return cls._parse_export_new(raw_sources_raw, products_raw)

    @classmethod
    def _parse_export_new(
        cls,
        raw_sources_raw: List[Any],
        products_raw: List[Any],
    ) -> ProductExportConfiguration:
        raw_sources: List[ExportRawSourceDefinition] = []
        for item in raw_sources_raw:
            if not isinstance(item, dict):
                raise ValidationError("export.raw_sources deve conter dict")
            raw_sources.append(
                ExportRawSourceDefinition(
                    source_key=cls._as_str(item.get("source_key"), "export.raw_sources.source_key"),
                    mode=cls._as_str(item.get("mode"), "export.raw_sources.mode"),
                    resolution=cls._as_str(item.get("resolution"), "export.raw_sources.resolution"),
                )
            )

        products: List[ExportProductDefinition] = []
        for item in products_raw:
            if not isinstance(item, dict):
                raise ValidationError("export.products deve conter dict")

            tasks_raw = item.get("tasks")
            if not isinstance(tasks_raw, list):
                raise ValidationError("export.products.tasks deve ser lista")

            tasks: List[ExportTaskDefinition] = []
            for t in tasks_raw:
                if not isinstance(t, dict):
                    raise ValidationError("export.products.tasks deve conter dict")
                tasks.append(
                    ExportTaskDefinition(
                        format=cls._as_str(t.get("format"), "export.products.tasks.format"),
                        call=cls._as_str(t.get("call"), "export.products.tasks.call"),
                    )
                )

            level_norm = cls._as_str(item.get("level"), "export.products.level").strip().lower()

            products.append(
                ExportProductDefinition(
                    scientific_product_key=cls._as_str(
                        item.get("scientific_product_key"),
                        "export.products.scientific_product_key",
                    ),
                    level=level_norm,
                    product_resolution=cls._as_str(
                        item.get("product_resolution"),
                        "export.products.product_resolution",
                    ),
                    source_key=cls._as_str(item.get("source_key"), "export.products.source_key"),
                    tasks=tasks,
                )
            )

        return ProductExportConfiguration(
            raw_sources=raw_sources,
            products=products,
        )

    @classmethod
    def _parse_publication(cls, raw: Dict[str, Any]) -> PublicationPathConfiguration:
        return PublicationPathConfiguration(
            nfs_root_path=cls._as_str(raw.get("nfs_root_path"), "publication.nfs_root_path"),
            public_root_url=cls._as_opt_str(raw.get("public_root_url")),
            path_pattern=cls._as_str(raw.get("path_pattern"), "publication.path_pattern"),
        )

    @classmethod
    def _parse_plugin(cls, raw: Dict[str, Any]) -> InstrumentAdapterPluginConfiguration:
        source_file = cls._as_str(raw.get("source_file"), "plugin.source_file")
        entrypoint = cls._as_str(raw.get("entrypoint"), "plugin.entrypoint")

        interface = cls._as_opt_str(raw.get("interface")) or "core.pipeline.instrument_adapter.InstrumentAdapter"
        adapter_class_name = cls._as_opt_str(raw.get("adapter_class_name"))

        docs = raw.get("docs")
        if docs is None:
            docs = {}
        if not isinstance(docs, dict):
            docs = {}

        return InstrumentAdapterPluginConfiguration(
            source_file=source_file,
            entrypoint=entrypoint,
            interface=interface,
            adapter_class_name=adapter_class_name,
            docs=docs,
        )
