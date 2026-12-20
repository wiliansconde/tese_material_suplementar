from __future__ import annotations

from typing import Protocol, List, Dict, Any, runtime_checkable

from core.external_contracts.time_series_ingestion.instrument_ingestion_runtime_spec import InstrumentIngestionRuntimeSpec
from core.external_contracts.time_series_ingestion.time_series_load_data_result import TimeSeriesLoadDataResult
from core.external_contracts.time_series_ingestion.time_series_specialist_generated_file import \
    TimeSeriesSpecialistGeneratedFile

@runtime_checkable
class TimeSeriesExportAdapter(Protocol):
    """
    CONTRATO DURO PARA EXPORTAÇÃO DE SÉRIES TEMPORAIS

    Regras inegociáveis:

    1. O pipeline SEMPRE passa apenas dados RAW.
    2. O plugin NÃO recebe nome de arquivo nem diretório de saída.
    3. O plugin decide como e onde escrever o arquivo temporário.
    4. O nome retornado pelo plugin NÃO tem valor semântico.
       O pipeline SEMPRE renomeia o arquivo antes da publicação.
    5. Métodos *Derived* são responsáveis por derivar internamente
       a partir dos dados RAW.
    6. O plugin NÃO publica, NÃO zipa, NÃO acessa banco
       e NÃO conhece regras do pipeline.
    """


    def GenerateFitsFileRawFormat(
        self,
        raw_records: List[Dict[str, Any]],
    ) -> TimeSeriesSpecialistGeneratedFile: ...

    def GenerateFitsFileDerivedFormat100ms(
        self,
        raw_records: List[Dict[str, Any]],
    ) -> TimeSeriesSpecialistGeneratedFile: ...

    def GenerateFitsFileDerivedFormat1s(
        self,
        raw_records: List[Dict[str, Any]],
    ) -> TimeSeriesSpecialistGeneratedFile: ...

    def GenerateCSVFileRawFormat(
        self,
        raw_records: List[Dict[str, Any]],
    ) -> TimeSeriesSpecialistGeneratedFile: ...

    def GenerateCSVFileDerivedFormat100ms(
        self,
        raw_records: List[Dict[str, Any]],
    ) -> TimeSeriesSpecialistGeneratedFile: ...

    def GenerateCSVFileDerivedFormat1s(
        self,
        raw_records: List[Dict[str, Any]],
    ) -> TimeSeriesSpecialistGeneratedFile: ...
