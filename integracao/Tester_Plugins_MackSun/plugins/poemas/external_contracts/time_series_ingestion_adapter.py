from __future__ import annotations

from typing import Protocol, runtime_checkable

from external_contracts.instrument_ingestion_runtime_spec import InstrumentIngestionRuntimeSpec
from external_contracts.time_series_load_data_result import TimeSeriesLoadDataResult


@runtime_checkable
class TimeSeriesIngestionAdapter(Protocol):


    def load_data(
        self,
        spec: InstrumentIngestionRuntimeSpec,
        file_full_path: str,
    ) -> TimeSeriesLoadDataResult: ...


