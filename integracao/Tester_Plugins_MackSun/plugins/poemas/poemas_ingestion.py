from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, List

from external_contracts.instrument_ingestion_runtime_spec import InstrumentIngestionRuntimeSpec
from external_contracts.time_series_ingestion_adapter import TimeSeriesIngestionAdapter
from external_contracts.time_series_load_data_result import TimeSeriesLoadDataResult
from poemas_binary_reader import read_and_decode_poemas_file
from poemas_utils import format_legacy_filepath


class PoemasIngestion(TimeSeriesIngestionAdapter):
    """
    Responsabilidade unica
    Converter arquivo binario POEMAS em registros RAW normalizados

    """

    def load_data(
        self,
        spec: InstrumentIngestionRuntimeSpec,
        file_full_path: str,
    ) -> TimeSeriesLoadDataResult:

        acquisition_mode = "DEFAULT"
        resolution = spec.native_resolutions_by_mode.get(acquisition_mode) or "10ms"

        header, data = read_and_decode_poemas_file(file_full_path)

        records = self._convert_binary_data_to_raw_records(
            instrument_name=spec.instrument_name,
            file_full_path=file_full_path,
            header=header,
            data=data,
        )

        if not records:
            raise ValueError("POEMAS load_data gerou 0 registros")

        observation_day = min(r["UTC_TIME"] for r in records)

        return TimeSeriesLoadDataResult(
            instrument_name=spec.instrument_name,
            acquisition_mode=acquisition_mode,
            data_time_resolution=resolution,
            data_level="raw",
            observation_day=observation_day,
            data_records=records,
            instrument_metadata={"source": file_full_path, "header": header},
            source_file_path=file_full_path,
            processing_warnings=[],
        )

    def _convert_binary_data_to_raw_records(
        self,
        instrument_name: str,
        file_full_path: str,
        header: Dict[str, Any],
        data: Any,
    ) -> List[Dict[str, Any]]:

        records: List[Dict[str, Any]] = []
        sequence = 0

        auxiliary = header.get("Auxiliary_obs") or header.get("Auxiliary_hkd") or {}
        date_text = str(auxiliary.get("DATE") or "")

        id_value = int(header.get("ID") or 0)
        nrec = int(auxiliary.get("NREC") or 0)
        nfreq = int(auxiliary.get("NFREQ") or 0)

        freqs_raw = auxiliary.get("FREQS")
        if freqs_raw is None:
            freqs_list: List[float] = []
        else:
            try:
                freqs_list = [float(x) for x in list(freqs_raw)]
            except Exception:
                freqs_list = []

        freq1 = round(float(freqs_list[0]), 4) if len(freqs_list) >= 1 else ""
        freq2 = round(float(freqs_list[1]), 4) if len(freqs_list) >= 2 else ""

        tbmin = round(float(auxiliary.get("TBMIN") or 0.0), 4)
        tbmax = round(float(auxiliary.get("TBMAX") or 0.0), 4)

        legacy_path = format_legacy_filepath(
            file_full_path=file_full_path,
            instrument_name=instrument_name,
        )

        for record in data:
            time_ms, elevation, azimuth, tb_matrix = record

            seconds = int(float(time_ms) / 1000.0)
            hh = seconds // 3600
            mm = (seconds % 3600) // 60
            ss = seconds % 60

            base_dt = datetime.strptime(
                f"{date_text} {hh:02d}:{mm:02d}:{ss:02d}.000",
                "%Y-%m-%d %H:%M:%S.%f",
            )

            for block in tb_matrix:
                for i in range(0, len(block), 4):
                    records.append(
                        {
                            "FILEPATH": legacy_path,
                            "FULL_FILE_PATH": file_full_path,
                            "TIME": seconds,
                            "UTC_TIME": base_dt,
                            "UTC_TIME_YEAR": base_dt.year,
                            "UTC_TIME_MONTH": base_dt.month,
                            "UTC_TIME_DAY": base_dt.day,
                            "UTC_TIME_HOUR": base_dt.hour,
                            "UTC_TIME_MINUTE": base_dt.minute,
                            "UTC_TIME_SECOND": base_dt.second,
                            "UTC_TIME_MILLISECOND": 0,
                            "ID": id_value,
                            "DATE": date_text,
                            "NREC": nrec,
                            "NFREQ": nfreq,
                            "FREQS": len(freqs_list),
                            "FREQ1": freq1,
                            "FREQ2": freq2,
                            "TBMIN": tbmin,
                            "TBMAX": tbmax,
                            "HOUR": f"{hh:02d}:{mm:02d}:{ss:02d}",
                            "ELE": round(float(elevation), 4),
                            "AZI": round(float(azimuth), 4),
                            "TBL45": round(float(block[i]), 4),
                            "TBR45": round(float(block[i + 1]), 4),
                            "TBL90": round(float(block[i + 2]), 4),
                            "TBR90": round(float(block[i + 3]), 4),
                            "OBJID": 0,
                            "PROC_SEQ": sequence,
                            "TELESCOPE": instrument_name,
                        }
                    )
                    sequence += 1

        self._apply_fixed_10ms_increment(records)
        return records

    def _apply_fixed_10ms_increment(self, records: List[Dict[str, Any]]) -> None:
        last_key = None
        millisecond_counter = 0

        for record in records:
            dt = record["UTC_TIME"]
            key = (dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second)

            if key != last_key:
                millisecond_counter = 0
                last_key = key

            record["UTC_TIME_MILLISECOND"] = millisecond_counter
            record["UTC_TIME"] = dt + timedelta(milliseconds=millisecond_counter)

            millisecond_counter += 10
            if millisecond_counter >= 1000:
                millisecond_counter = 0
