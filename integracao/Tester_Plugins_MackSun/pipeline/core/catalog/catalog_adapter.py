# path: core/catalog/catalog_adapter.py

from __future__ import annotations

from typing import Any, Dict

from core.catalog.instrument_processing_configuration_parser import InstrumentProcessingConfigurationParser
from core.contracts.errors import CatalogSchemaError, ValidationError
from core.contracts.instrument_processing_configuration import InstrumentProcessingConfiguration


class CatalogAdapter:
    def normalize(self, raw: Dict[str, Any]) -> InstrumentProcessingConfiguration:
        try:
            return InstrumentProcessingConfigurationParser.parse(raw)
        except ValidationError as e:
            inst = ""
            if isinstance(raw, dict):
                try:
                    inst = str(raw.get("instrument") or raw.get("_id") or "").strip().upper()
                except Exception:
                    inst = ""

            msg = str(e)
            if inst:
                msg = f"instrument={inst} {msg}"

            raise CatalogSchemaError(msg) from e
