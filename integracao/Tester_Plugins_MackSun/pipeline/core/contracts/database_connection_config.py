from dataclasses import dataclass

from core.contracts.errors import ValidationError


@dataclass(frozen=True, slots=True)
class DatabaseConnectionConfig:
    host: str
    port: int
    auth_source: str
    options: str

    def __post_init__(self) -> None:
        if not str(self.host or "").strip():
            raise ValidationError("DatabaseConnectionConfig.host obrigatorio")

        if not isinstance(self.port, int):
            raise ValidationError("DatabaseConnectionConfig.port deve ser int")

        if self.port <= 0:
            raise ValidationError("DatabaseConnectionConfig.port deve ser maior que 0")

        if not str(self.auth_source or "").strip():
            raise ValidationError("DatabaseConnectionConfig.auth_source obrigatorio")

        if not isinstance(self.options, str):
            raise ValidationError("DatabaseConnectionConfig.options deve ser string")
