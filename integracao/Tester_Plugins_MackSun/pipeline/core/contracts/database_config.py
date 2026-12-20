from dataclasses import dataclass

from core.contracts.database_connection_config import DatabaseConnectionConfig
from core.contracts.errors import ValidationError


@dataclass(frozen=True, slots=True)
class DatabaseConfig:
    db_name: str
    connection: DatabaseConnectionConfig

    def __post_init__(self) -> None:
        if not str(self.db_name or "").strip():
            raise ValidationError("DatabaseConfig.db_name obrigatorio")

        if not isinstance(self.connection, DatabaseConnectionConfig):
            raise ValidationError("DatabaseConfig.connection invalido")
