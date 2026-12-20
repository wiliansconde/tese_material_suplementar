from dataclasses import dataclass

from core.contracts.errors import ValidationError


@dataclass(frozen=True, slots=True)
class PartitionConfig:
    target_docs_per_collection: int
    sun_hours_per_day: int

    def __post_init__(self) -> None:
        if isinstance(self.target_docs_per_collection, bool):
            raise ValidationError("PartitionConfig.target_docs_per_collection deve ser int")

        if not isinstance(self.target_docs_per_collection, int):
            raise ValidationError("PartitionConfig.target_docs_per_collection deve ser int")

        if self.target_docs_per_collection <= 0:
            raise ValidationError("PartitionConfig.target_docs_per_collection deve ser maior que 0")

        if isinstance(self.sun_hours_per_day, bool):
            raise ValidationError("PartitionConfig.sun_hours_per_day deve ser int")

        if not isinstance(self.sun_hours_per_day, int):
            raise ValidationError("PartitionConfig.sun_hours_per_day deve ser int")

        if self.sun_hours_per_day <= 0 or self.sun_hours_per_day > 24:
            raise ValidationError("PartitionConfig.sun_hours_per_day deve estar entre 1 e 24")
