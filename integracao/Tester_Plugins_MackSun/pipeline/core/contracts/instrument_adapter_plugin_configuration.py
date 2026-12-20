from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

from core.contracts.errors import ValidationError


@dataclass(frozen=True, slots=True)
class InstrumentAdapterPluginConfiguration:
    source_file: str
    entrypoint: str
    interface: str = "core.pipeline.instrument_adapter.InstrumentAdapter"
    adapter_class_name: str = ""
    docs: Dict[str, Any] = None

    def __post_init__(self) -> None:
        if not isinstance(self.source_file, str) or not self.source_file.strip():
            raise ValidationError("PluginConfig.source_file obrigatorio")

        if not isinstance(self.entrypoint, str) or not self.entrypoint.strip():
            raise ValidationError("PluginConfig.entrypoint obrigatorio")

        if not isinstance(self.interface, str) or not self.interface.strip():
            raise ValidationError("PluginConfig.interface invalido")

        if not isinstance(self.adapter_class_name, str):
            raise ValidationError("PluginConfig.adapter_class_name deve ser str")

        if self.docs is None:
            object.__setattr__(self, "docs", {})
        elif not isinstance(self.docs, dict):
            raise ValidationError("PluginConfig.docs deve ser dict")
