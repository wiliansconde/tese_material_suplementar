from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from core.contracts.errors import ValidationError


@dataclass(frozen=True, slots=True)
class ExportRawSourceDefinition:
    source_key: str
    mode: str
    resolution: str

    def __post_init__(self) -> None:
        if not str(self.source_key or "").strip():
            raise ValidationError("export.raw_sources.source_key obrigatorio")
        if not str(self.mode or "").strip():
            raise ValidationError("export.raw_sources.mode obrigatorio")
        if not str(self.resolution or "").strip():
            raise ValidationError("export.raw_sources.resolution obrigatorio")


@dataclass(frozen=True, slots=True)
class ExportTaskDefinition:
    format: str
    call: str

    def __post_init__(self) -> None:
        if not str(self.format or "").strip():
            raise ValidationError("export.products.tasks.format obrigatorio")
        if not str(self.call or "").strip():
            raise ValidationError("export.products.tasks.call obrigatorio")


@dataclass(frozen=True, slots=True)
class ExportProductDefinition:
    scientific_product_key: str
    level: str
    product_resolution: str
    source_key: str
    tasks: List[ExportTaskDefinition] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not str(self.scientific_product_key or "").strip():
            raise ValidationError("export.products.scientific_product_key obrigatorio")

        lvl = str(self.level or "").strip().lower()
        if lvl not in {"raw", "derived"}:
            raise ValidationError("export.products.level deve ser raw ou derived")
        if lvl != self.level:
            raise ValidationError("export.products.level deve estar normalizado")

        if not str(self.product_resolution or "").strip():
            raise ValidationError("export.products.product_resolution obrigatorio")

        if not str(self.source_key or "").strip():
            raise ValidationError("export.products.source_key obrigatorio")

        if not isinstance(self.tasks, list) or not self.tasks:
            raise ValidationError("export.products.tasks obrigatorio e nao pode ser vazio")


@dataclass(frozen=True, slots=True)
class ProductExportConfiguration:
    raw_sources: List[ExportRawSourceDefinition]
    products: List[ExportProductDefinition]

    def __post_init__(self) -> None:
        if not isinstance(self.raw_sources, list) or not self.raw_sources:
            raise ValidationError("export.raw_sources obrigatorio e nao pode ser vazio")

        if not isinstance(self.products, list) or not self.products:
            raise ValidationError("export.products obrigatorio e nao pode ser vazio")

        keys = [s.source_key for s in self.raw_sources]
        if len(set(keys)) != len(keys):
            raise ValidationError("export.raw_sources possui source_key duplicado")

        keys_set = set(keys)
        for p in self.products:
            if p.source_key not in keys_set:
                raise ValidationError(f"export.products referencia source_key inexistente: {p.source_key}")
