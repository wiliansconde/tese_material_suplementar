# plugins/poemas/instrument.py

from __future__ import annotations

from external_contracts.time_series_export_adapter import TimeSeriesExportAdapter
from external_contracts.time_series_ingestion_adapter import (
    TimeSeriesIngestionAdapter,
)
from poemas_export import PoemasExport
from poemas_ingestion import PoemasIngestion


class PoemasInstrument(TimeSeriesIngestionAdapter, TimeSeriesExportAdapter):
    """Implementa os contratos de ingestão e exportação do POEMAS."""

    def __init__(self) -> None:
        self._ingestion = PoemasIngestion()
        self._export = PoemasExport()

    def load_data(self, spec, file_full_path):
        return self._ingestion.load_data(spec, file_full_path)

    def GenerateFitsFileRawFormat(self, raw_records):
        return self._export.GenerateFitsFileRawFormat(raw_records)

    def GenerateFitsFileDerivedFormat100ms(self, raw_records):
        return self._export.GenerateFitsFileDerivedFormat100ms(raw_records)

    def GenerateFitsFileDerivedFormat1s(self, raw_records):
        return self._export.GenerateFitsFileDerivedFormat1s(raw_records)

    def GenerateCSVFileRawFormat(self, raw_records):
        return self._export.GenerateCSVFileRawFormat(raw_records)

    def GenerateCSVFileDerivedFormat100ms(self, raw_records):
        return self._export.GenerateCSVFileDerivedFormat100ms(raw_records)

    def GenerateCSVFileDerivedFormat1s(self, raw_records):
        return self._export.GenerateCSVFileDerivedFormat1s(raw_records)


def build_instrument():
    return PoemasInstrument()
