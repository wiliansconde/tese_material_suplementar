# path: infrastructure/filesystem/scientific_product_file_publisher.py

from __future__ import annotations

from dataclasses import dataclass
import os
import shutil
import zipfile

from core.contracts.errors import ValidationError


@dataclass(frozen=True, slots=True)
class PublishedFileResult:
    nfs_file_full_path: str
    nfs_zip_full_path: str


class ScientificProductFilePublisher:
    """
    Infra IO
    Cria diretorio
    Renomeia
    Compacta
    Remove arquivo original apos zip
    """

    def publish_and_zip(
        self,
        source_tmp_file_full_path: str,
        nfs_target_dir: str,
        nfs_filename: str,
    ) -> PublishedFileResult:
        src = str(source_tmp_file_full_path or "").strip()
        if not src:
            raise ValidationError("source_tmp_file_full_path obrigatorio")

        dst_dir = str(nfs_target_dir or "").strip()
        if not dst_dir:
            raise ValidationError("nfs_target_dir obrigatorio")

        dst_name = str(nfs_filename or "").strip()
        if not dst_name:
            raise ValidationError("nfs_filename obrigatorio")

        if not os.path.isabs(src):
            raise ValidationError("source_tmp_file_full_path deve ser absoluto")

        if not os.path.isfile(src):
            raise ValidationError("arquivo temporario nao existe")

        os.makedirs(dst_dir, exist_ok=True)

        dst_file = os.path.join(dst_dir, dst_name)

        if os.path.abspath(src) != os.path.abspath(dst_file):
            shutil.move(src, dst_file)

        zip_path = f"{dst_file}.zip"

        self._zip_one_file(
            zip_path=zip_path,
            file_full_path=dst_file,
        )

        if not os.path.isfile(zip_path):
            raise ValidationError("falha ao gerar zip do arquivo")

        try:
            os.remove(dst_file)
        except Exception as e:
            raise ValidationError(f"falha ao remover arquivo original apos zip {dst_file}") from e

        return PublishedFileResult(
            nfs_file_full_path=os.path.abspath(dst_file),
            nfs_zip_full_path=os.path.abspath(zip_path),
        )

    @staticmethod
    def _zip_one_file(
        zip_path: str,
        file_full_path: str,
    ) -> None:
        arcname = os.path.basename(file_full_path)
        with zipfile.ZipFile(
            zip_path,
            "w",
            compression=zipfile.ZIP_DEFLATED,
        ) as z:
            z.write(file_full_path, arcname=arcname)