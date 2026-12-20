from dataclasses import dataclass

from core.contracts.errors import ValidationError


@dataclass(frozen=True, slots=True)
class PublicationPathConfiguration:
    nfs_root_path: str
    public_root_url: str
    path_pattern: str

    def __post_init__(self) -> None:
        if not self.nfs_root_path:
            raise ValidationError("PublicationConfig.nfs_root_path obrigatorio")
        if not self.path_pattern:
            raise ValidationError("PublicationConfig.path_pattern obrigatorio")