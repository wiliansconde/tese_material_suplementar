# path: core/pipeline/time_series_export/export_publication_path_service.py

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from core.contracts.errors import ValidationError
from core.contracts.publication_path_configuration import PublicationPathConfiguration


@dataclass(frozen=True, slots=True)
class ExportPublicationTarget:
    nfs_target_dir: str
    nfs_filename: str
    blob_path: str
    public_url: str


class ExportPublicationPathService:
    """
    Core puro
    So strings
    Sem IO
    """

    @staticmethod
    def build(
        publication: PublicationPathConfiguration,
        instrument_name: str,
        target_date: datetime,
        scientific_product_key: str,
        product_resolution: str,
        file_format: str,
        token: str,
    ) -> ExportPublicationTarget:
        inst = str(instrument_name or "").strip().upper()
        if not inst:
            raise ValidationError("instrument_name obrigatorio")

        spk = str(scientific_product_key or "").strip()
        if not spk:
            raise ValidationError("scientific_product_key obrigatorio")

        res = str(product_resolution or "").strip()
        if not res:
            raise ValidationError("product_resolution obrigatorio")

        fmt = str(file_format or "").strip().upper()
        if not fmt:
            raise ValidationError("file_format obrigatorio")

        tkn = str(token or "").strip()
        if not tkn:
            raise ValidationError("token obrigatorio")

        base_dir = str(publication.nfs_root_path or "").strip()
        if not base_dir:
            raise ValidationError("publication.nfs_root_path obrigatorio")

        rel_dir = ExportPublicationPathService._render_pattern(
            pattern=str(publication.path_pattern or "").strip(),
            instrument_lower=inst.lower(),
            yyyy=f"{target_date.year:04d}",
            mm=f"{target_date.month:02d}",
            dd=f"{target_date.day:02d}",
        )

        nfs_target_dir = ExportPublicationPathService._join_path(base_dir, rel_dir)

        safe_spk = ExportPublicationPathService._safe_token(spk)
        safe_fmt = ExportPublicationPathService._safe_token(fmt)
        safe_tkn = ExportPublicationPathService._safe_token(tkn)

        nfs_filename = f"{inst}_{safe_spk}_{safe_fmt}_{safe_tkn}.{fmt.lower()}"

        blob_path = ExportPublicationPathService._join_path(rel_dir, nfs_filename)

        public_url = ""
        base_url = str(publication.public_root_url or "").strip()
        if base_url:
            public_url = ExportPublicationPathService._join_url(base_url, blob_path)

        return ExportPublicationTarget(
            nfs_target_dir=nfs_target_dir,
            nfs_filename=nfs_filename,
            blob_path=blob_path.replace("\\", "/"),
            public_url=public_url,
        )

    @staticmethod
    def _render_pattern(
        pattern: str,
        instrument_lower: str,
        yyyy: str,
        mm: str,
        dd: str,
    ) -> str:
        if not pattern:
            raise ValidationError("publication.path_pattern obrigatorio")

        out = pattern
        out = out.replace("{instrument_lower}", instrument_lower)
        out = out.replace("{yyyy}", yyyy)
        out = out.replace("{mm}", mm)
        out = out.replace("{dd}", dd)

        return out.strip().strip("/").strip("\\")

    @staticmethod
    def _join_path(a: str, b: str) -> str:
        a2 = str(a or "").rstrip("/").rstrip("\\")
        b2 = str(b or "").lstrip("/").lstrip("\\")
        if not a2:
            return b2
        if not b2:
            return a2
        return f"{a2}/{b2}"

    @staticmethod
    def _join_url(base_url: str, rel_path: str) -> str:
        a = str(base_url or "").rstrip("/")
        b = str(rel_path or "").lstrip("/")
        if not a:
            return b
        if not b:
            return a
        return f"{a}/{b}"

    @staticmethod
    def _safe_token(v: str) -> str:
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