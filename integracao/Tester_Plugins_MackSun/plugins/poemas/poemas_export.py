# path: instruments/poemas/poemas_export.py

from __future__ import annotations

from typing import Any, Dict, List
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
import uuid

import os
import csv
import numpy as np
from astropy.io import fits

from external_contracts.time_series_export_adapter import TimeSeriesExportAdapter
from external_contracts.time_series_specialist_generated_file import TimeSeriesSpecialistGeneratedFile
from poemas_utils import get_specialist_tmp_dir, extract_target_date_from_records, format_float_4


@dataclass(frozen=True, slots=True)
class _PoemasMeta:
    filename: str
    origin: str
    telescop: str
    instrume: str
    observat: str
    station: str
    tz: str
    date_obs: str
    t_start: str
    t_end: str
    n_record: int
    frequen: str
    fileres: str
    level: str


class PoemasExport(TimeSeriesExportAdapter):
    """
    Responsabilidade unica
    Gerar arquivos FITS e CSV a partir de dados RAW

    """

    def GenerateFitsFileRawFormat(self, raw_records: List[Dict[str, Any]]) -> TimeSeriesSpecialistGeneratedFile:
        return self._generate_fits(
            raw_records,
            level="raw",
            scientific_product_key="raw_10ms",
            product_resolution="10ms",
        )

    def GenerateFitsFileDerivedFormat100ms(self, raw_records: List[Dict[str, Any]]) -> TimeSeriesSpecialistGeneratedFile:
        derived = self._derive_raw_to_fixed_windows(raw_records, 10)
        return self._generate_fits(
            derived,
            level="derived",
            scientific_product_key="derived_100ms",
            product_resolution="100ms",
        )

    def GenerateFitsFileDerivedFormat1s(self, raw_records: List[Dict[str, Any]]) -> TimeSeriesSpecialistGeneratedFile:
        derived = self._derive_raw_to_fixed_windows(raw_records, 100, include_partial=True)
        return self._generate_fits(
            derived,
            level="derived",
            scientific_product_key="derived_1s",
            product_resolution="1s",
        )

    def GenerateCSVFileRawFormat(self, raw_records: List[Dict[str, Any]]) -> TimeSeriesSpecialistGeneratedFile:
        return self._generate_csv(
            raw_records,
            level="raw",
            scientific_product_key="raw_10ms",
            product_resolution="10ms",
        )

    def GenerateCSVFileDerivedFormat100ms(self, raw_records: List[Dict[str, Any]]) -> TimeSeriesSpecialistGeneratedFile:
        derived = self._derive_raw_to_fixed_windows(raw_records, 10)
        return self._generate_csv(
            derived,
            level="derived",
            scientific_product_key="derived_100ms",
            product_resolution="100ms",
        )

    def GenerateCSVFileDerivedFormat1s(self, raw_records: List[Dict[str, Any]]) -> TimeSeriesSpecialistGeneratedFile:
        derived = self._derive_raw_to_fixed_windows(raw_records, 100, include_partial=True)
        return self._generate_csv(
            derived,
            level="derived",
            scientific_product_key="derived_1s",
            product_resolution="1s",
        )

    def _derive_raw_to_fixed_windows(
        self,
        raw_records: List[Dict[str, Any]],
        window_size: int,
        *,
        include_partial: bool = False,
    ) -> List[Dict[str, Any]]:
        if not raw_records:
            return []

        out: List[Dict[str, Any]] = []
        numeric_fields = ["TBMAX", "TBMIN", "ELE", "AZI", "TBL45", "TBR45", "TBL90", "TBR90"]

        i = 0
        n = len(raw_records)

        while i < n:
            chunk = raw_records[i : i + window_size]
            if len(chunk) < window_size and not include_partial:
                break
            mid = dict(chunk[len(chunk) // 2])

            for field in numeric_fields:
                values = []
                for r in chunk:
                    try:
                        values.append(float(r.get(field)))
                    except Exception:
                        pass
                mid[field] = format_float_4(float(np.mean(values))) if values else "0.0000"

            out.append(mid)
            i += window_size

        return out

    @staticmethod
    def _print_space_fits_doc_file() -> str:
        return " " * 3

    @staticmethod
    def _as_utc(dt: Any) -> datetime:
        if not isinstance(dt, datetime):
            raise ValueError("UTC_TIME deve ser datetime")
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    @staticmethod
    def _fmt_iso_no_ms(dt: datetime) -> str:
        return dt.strftime("%Y-%m-%dT%H:%M:%S")

    @staticmethod
    def _fmt_iso_ms_no_tz(dt: datetime) -> str:
        return dt.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]

    @staticmethod
    def _fmt_iso_ms_sp_tz(dt: datetime) -> str:
        sp_tz = timezone(timedelta(hours=-3))
        local = dt.astimezone(sp_tz)
        base = local.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
        off = local.strftime("%z")
        off2 = off[:3] + ":" + off[3:]
        return base + off2

    @staticmethod
    def _safe_name_token(v: str) -> str:
        s = str(v or "").strip()
        if not s:
            return ""
        out = []
        for ch in s:
            o = ord(ch)
            if (48 <= o <= 57) or (65 <= o <= 90) or (97 <= o <= 122) or ch in {"_", "."}:
                out.append(ch)
            else:
                out.append("_")
        return "".join(out)

    def _build_output_filename(
        self,
        records: List[Dict[str, Any]],
        scientific_product_key: str,
        fmt: str,
        ext: str,
    ) -> str:
        first_time = self._as_utc(records[0].get("UTC_TIME"))
        date_yyyymmdd = first_time.strftime("%Y%m%d")

        instrument = "POEMAS"
        spk = self._safe_name_token(scientific_product_key)
        fmt2 = self._safe_name_token(fmt.upper())
        token = uuid.uuid4().hex[:12]

        base = f"{instrument}_{spk}_{date_yyyymmdd}_{fmt2}_{token}"
        return f"{base}.{ext}"

    def _build_meta(self, output_filename: str, records: List[Dict[str, Any]], resolution: str, level: str) -> _PoemasMeta:
        first_time = self._as_utc(records[0].get("UTC_TIME"))
        last_time = self._as_utc(records[-1].get("UTC_TIME"))

        isodate = first_time.strftime("%Y-%m-%d")
        t_start = isodate + "T" + first_time.strftime("%H:%M:%S")
        t_end = isodate + "T" + last_time.strftime("%H:%M:%S")

        return _PoemasMeta(
            filename=str(output_filename),
            origin="CRAAM/Universidade Presbiteriana Mackenzie",
            telescop="POlarization Emission of Millimeter Activity at the Sun (POEMAS)",
            instrume="POlarization Emission of Millimeter Activity at the Sun (POEMAS)",
            observat="CASLEO",
            station="Lat = -31.79852700, Lon = -69.29558300, Height = 2.552 km",
            tz="GMT-3",
            date_obs=isodate,
            t_start=t_start,
            t_end=t_end,
            n_record=len(records),
            frequen="45GHz / 90GHz",
            fileres=str(resolution),
            level=str(level),
        )

    def _generate_fits(
        self,
        records: List[Dict[str, Any]],
        level: str,
        scientific_product_key: str,
        product_resolution: str,
    ) -> TimeSeriesSpecialistGeneratedFile:
        if not records:
            raise ValueError("records vazio")

        output_dir = get_specialist_tmp_dir("poemas")

        filename = self._build_output_filename(
            records=records,
            scientific_product_key=scientific_product_key,
            fmt="FITS",
            ext="fits",
        )
        full_path = os.path.join(output_dir, filename)

        meta = self._build_meta(
            output_filename=os.path.basename(full_path),
            records=records,
            resolution=product_resolution,
            level=level,
        )
        self._write_fits_file(full_path, records, meta)

        return TimeSeriesSpecialistGeneratedFile(
            instrument_name="POEMAS",
            target_date=extract_target_date_from_records(records),
            level=level,
            scientific_product_key=scientific_product_key,
            product_resolution=product_resolution,
            generated_file_format="FITS",
            generated_file_full_path=os.path.abspath(full_path),
        )

    def _generate_csv(
        self,
        records: List[Dict[str, Any]],
        level: str,
        scientific_product_key: str,
        product_resolution: str,
    ) -> TimeSeriesSpecialistGeneratedFile:
        if not records:
            raise ValueError("records vazio")

        output_dir = get_specialist_tmp_dir("poemas")

        filename = self._build_output_filename(
            records=records,
            scientific_product_key=scientific_product_key,
            fmt="CSV",
            ext="csv",
        )
        full_path = os.path.join(output_dir, filename)

        meta = self._build_meta(
            output_filename=os.path.basename(full_path),
            records=records,
            resolution=product_resolution,
            level=level,
        )
        self._write_csv_file(full_path, records, meta)

        return TimeSeriesSpecialistGeneratedFile(
            instrument_name="POEMAS",
            target_date=extract_target_date_from_records(records),
            level=level,
            scientific_product_key=scientific_product_key,
            product_resolution=product_resolution,
            generated_file_format="CSV",
            generated_file_full_path=os.path.abspath(full_path),
        )

    def _write_fits_file(
        self,
        path: str,
        records: List[Dict[str, Any]],
        meta: _PoemasMeta,
    ) -> None:
        header = fits.Header()
        header.add_blank()
        header.add_comment("")

        header["FILENAME"] = meta.filename
        header["ORIGIN"] = meta.origin
        header["TELESCOP"] = meta.telescop
        header["INSTRUME"] = meta.instrume
        header["OBSERVAT"] = meta.observat
        header["STATION"] = meta.station
        header["TZ"] = meta.tz
        header["DATE-OBS"] = meta.date_obs
        header["T_START"] = meta.t_start
        header["T_END"] = meta.t_end
        header["N_RECORD"] = int(meta.n_record)
        header["FREQUEN"] = meta.frequen
        header["FILERES"] = meta.fileres
        header["LEVEL"] = meta.level

        s = self._print_space_fits_doc_file()

        header.add_comment("COPYRIGHT. Grant of use.")
        header.add_comment("These data are property of Universidade Presbiteriana Mackenzie.")
        header.add_comment("The Centro de Radio Astronomia e Astrofisica Mackenzie is reponsible")
        header.add_comment("for their distribution. Grant of use permission is given for Academic ")
        header.add_comment("purposes only.")

        header.add_comment("Main Header: General metadata about the observation export")

        header.add_comment(s + "FILENAME: Name of the generated FITS file")
        header.add_comment(s + "INSTRUME: Instrument name")
        header.add_comment(s + "TELESCOP: Telescope name")
        header.add_comment(s + "ORIGIN: Producing institution")
        header.add_comment(s + "OBSERVAT: Observatory site name")
        header.add_comment(s + "STATION: Latitude, longitude, and altitude")
        header.add_comment(s + "TZ: Time zone reference")
        header.add_comment(s + "DATE-OBS: Date of the observation (YYYY-MM-DD)")
        header.add_comment(s + "T_START / T_END: Observation start/end in ISO 8601 format")
        header.add_comment("N_RECORD: Number of data rows (time samples) in the binary table")
        header.add_comment(s + "FREQUEN: Frequency bands and channel mapping")
        header.add_comment(s + "LEVEL: Data level of this file")

        header.add_comment("DATA LEVEL NOTES")
        header.add_comment("When LEVEL = raw: this file contains the raw time series as registered by the instrument acquisition system.")
        header.add_comment("")
        header.add_comment("When LEVEL = derived: data are derived from the raw series by applying")
        header.add_comment("the arithmetic mean of each set of consecutive samples within non-overlapping intervals.")
        header.add_comment("The timestamp of each record refers to the center of its aggregation window.")

        header.add_comment("DATA RESOLUTION NOTES")
        header.add_comment("FILERES indicates the temporal resolution of this file.")
        header.add_comment("When FILERES = 10ms and LEVEL = raw: contains the raw samples supplied for the observation day")
        header.add_comment("at the cadence registered by the instrument acquisition system.")
        header.add_comment("When FILERES = 100ms and LEVEL = derived: data are derived from the 10ms raw series by applying")
        header.add_comment("the arithmetic mean of each set of 10 consecutive samples within non-overlapping 100ms intervals.")
        header.add_comment("The timestamp of each record refers to the center of its 100ms window.")
        header.add_comment("When FILERES = 1s and LEVEL = derived: data are derived from the 10ms raw series by applying")
        header.add_comment("the arithmetic mean of each set of 100 consecutive samples within non-overlapping 1s intervals.")
        header.add_comment("The timestamp of each record refers to the center of its 1s window.")

        primary_hdu = fits.PrimaryHDU(header=header)

        col_iso_datetime = fits.Column(
            name="ISO_DATETIME",
            format="A23",
            array=[self._fmt_iso_ms_no_tz(self._as_utc(r.get("UTC_TIME"))) for r in records],
        )
        col_tbmax = fits.Column(name="TBMAX", format="D", array=[float(r["TBMAX"]) for r in records])
        col_tbmin = fits.Column(name="TBMIN", format="D", array=[float(r["TBMIN"]) for r in records])
        col_nfreq = fits.Column(name="NFREQ", format="I", array=[int(r["NFREQ"]) for r in records])
        col_ele = fits.Column(name="ELE", format="D", array=[float(r["ELE"]) for r in records])
        col_azi = fits.Column(name="AZI", format="D", array=[float(r["AZI"]) for r in records])
        col_tbl45 = fits.Column(name="TBL45", format="D", array=[float(r["TBL45"]) for r in records])
        col_tbr45 = fits.Column(name="TBR45", format="D", array=[float(r["TBR45"]) for r in records])
        col_tbl90 = fits.Column(name="TBL90", format="D", array=[float(r["TBL90"]) for r in records])
        col_tbr90 = fits.Column(name="TBR90", format="D", array=[float(r["TBR90"]) for r in records])

        cols = fits.ColDefs(
            [col_iso_datetime, col_tbmax, col_tbmin, col_nfreq, col_ele, col_azi, col_tbl45, col_tbr45, col_tbl90, col_tbr90]
        )
        data_hdu = fits.BinTableHDU.from_columns(cols, name="DataTable")

        primary_hdu.header.add_comment("")
        primary_hdu.header.add_comment("Table: Data Table - Contains detailed observation data records")
        primary_hdu.header.add_comment(s + "ISO_DATETIME: Date and time in ISO 8601 format with milliseconds (YYYY-MM-DDTHH:MM:SS.sss)")
        primary_hdu.header.add_comment(s + "TBMAX: Maximum brightness temperature (in Kelvin)")
        primary_hdu.header.add_comment(s + "TBMIN: Minimum brightness temperature (in Kelvin)")
        primary_hdu.header.add_comment(s + "NFREQ: Number of observed frequencies")
        primary_hdu.header.add_comment(s + "ELE: Telescope elevation in degrees")
        primary_hdu.header.add_comment(s + "AZI: Telescope azimuth in degrees")
        primary_hdu.header.add_comment(s + "TBL45: Left polarization brightness temperature at 45 GHz (Kelvin)")
        primary_hdu.header.add_comment(s + "TBR45: Right polarization brightness temperature at 45 GHz (Kelvin)")
        primary_hdu.header.add_comment(s + "TBL90: Left polarization brightness temperature at 90 GHz (Kelvin)")
        primary_hdu.header.add_comment(s + "TBR90: Right polarization brightness temperature at 90 GHz (Kelvin)")

        fits.HDUList([primary_hdu, data_hdu]).writeto(path, overwrite=True)

    def _write_csv_file(
            self,
            path: str,
            records: List[Dict[str, Any]],
            meta: _PoemasMeta,
    ) -> None:
        columns = [
            "ISO_DATETIME",
            "TBMAX",
            "TBMIN",
            "NFREQ",
            "ELE",
            "AZI",
            "TBL45",
            "TBR45",
            "TBL90",
            "TBR90",
        ]

        def _safe_float_4(v: Any) -> str:
            try:
                return format_float_4(float(v))
            except Exception:
                return ""

        def _safe_int(v: Any) -> str:
            try:
                return str(int(v))
            except Exception:
                return ""

        s = self._print_space_fits_doc_file()

        doc_lines = [
            "",
            "COPYRIGHT. Grant of use.",
            "These data are property of Universidade Presbiteriana Mackenzie.",
            "The Centro de Radio Astronomia e Astrofisica Mackenzie is reponsible",
            "for their distribution. Grant of use permission is given for Academic ",
            "purposes only.",
            "Main Header: General metadata about the observation export",
            s + "FILENAME: Name of the generated FITS file",
            s + "INSTRUME: Instrument name",
            s + "TELESCOP: Telescope name",
            s + "ORIGIN: Producing institution",
            s + "OBSERVAT: Observatory site name",
            s + "STATION: Latitude, longitude, and altitude",
            s + "TZ: Time zone reference",
            s + "DATE-OBS: Date of the observation (YYYY-MM-DD)",
            s + "T_START / T_END: Observation start/end in ISO 8601 format",
            s + "N_RECORD: Number of data rows (time samples) in the binary table",
            s + "FREQUEN: Frequency bands and channel mapping",
            s + "LEVEL: Data level of this file",
            s + "DATA LEVEL NOTES",
            s + s + "When LEVEL = raw: this file contains the raw time series as registered by the instrument acquisition system.",
            "",
            s + s + "When LEVEL = derived: data are derived from the raw series by applying",
            s + s + "the arithmetic mean of each set of consecutive samples within non-overlapping intervals.",
            s + s + "The timestamp of each record refers to the center of its aggregation window.",
            s + s + "DATA RESOLUTION NOTES",
            "",
            s +"FILERES indicates the temporal resolution of this file.",
            s + s + "When FILERES = 10ms and LEVEL = raw: contains the raw samples supplied for the observation day",
            s + s + "at the cadence registered by the instrument acquisition system.",
            "",
            s + s + "When FILERES = 100ms and LEVEL = derived: data are derived from the 10ms raw series by applying",
            s + s + "the arithmetic mean of each set of 10 consecutive samples within non-overlapping 100ms intervals.",
            s + s + "The timestamp of each record refers to the center of its 100ms window.",
            "",
            s + s + "When FILERES = 1s and LEVEL = derived: data are derived from the 10ms raw series by applying",
            s + s + "the arithmetic mean of each set of 100 consecutive samples within non-overlapping 1s intervals.",
            s + s + "The timestamp of each record refers to the center of its 1s window.",
            "",
            "ITEMS - Contains detailed observation data records",
            s + "ISO_DATETIME: Date and time in ISO 8601 format with milliseconds (YYYY-MM-DDTHH:MM:SS.sss)",
            s + "TBMAX: Maximum brightness temperature (in Kelvin)",
            s + "TBMIN: Minimum brightness temperature (in Kelvin)",
            s + "NFREQ: Number of observed frequencies",
            s + "ELE: Telescope elevation in degrees",
            s + "AZI: Telescope azimuth in degrees",
            s + "TBL45: Left polarization brightness temperature at 45 GHz (Kelvin)",
            s + "TBR45: Right polarization brightness temperature at 45 GHz (Kelvin)",
            s + "TBL90: Left polarization brightness temperature at 90 GHz (Kelvin)",
            s + "TBR90: Right polarization brightness temperature at 90 GHz (Kelvin)",
        ]

        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter="|", quoting=csv.QUOTE_MINIMAL)

            w.writerow(["#DOCUMENTATION", ""])
            for line in doc_lines:
                w.writerow([line, ""])
            w.writerow([])

            w.writerow(["#HEADER", ""])
            w.writerow(["FILENAME", meta.filename])
            w.writerow(["ORIGIN", meta.origin])
            w.writerow(["TELESCOP", meta.telescop])
            w.writerow(["INSTRUME", meta.instrume])
            w.writerow(["OBSERVAT", meta.observat])
            w.writerow(["STATION", meta.station])
            w.writerow(["TZ", meta.tz])
            w.writerow(["DATE-OBS", meta.date_obs])
            w.writerow(["T_START", meta.t_start])
            w.writerow(["T_END", meta.t_end])
            w.writerow(["N_RECORD", str(int(meta.n_record))])
            w.writerow(["FREQUEN", meta.frequen])
            w.writerow(["FILERES", meta.fileres])
            w.writerow(["LEVEL", meta.level])

            w.writerow([])

            w.writerow(["#ITEMS", ""])
            w.writerow(columns)

            for r in records:
                dt_utc = self._as_utc(r.get("UTC_TIME"))
                iso = self._fmt_iso_ms_sp_tz(dt_utc)
                w.writerow(
                    [
                        iso,
                        _safe_float_4(r.get("TBMAX")),
                        _safe_float_4(r.get("TBMIN")),
                        _safe_int(r.get("NFREQ")),
                        _safe_float_4(r.get("ELE")),
                        _safe_float_4(r.get("AZI")),
                        _safe_float_4(r.get("TBL45")),
                        _safe_float_4(r.get("TBR45")),
                        _safe_float_4(r.get("TBL90")),
                        _safe_float_4(r.get("TBR90")),
                    ]
                )
