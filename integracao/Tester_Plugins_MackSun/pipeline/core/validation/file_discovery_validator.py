

from pathlib import Path

from core.contracts.discovery_file_scan_config import DiscoveryFileScanConfig
from core.contracts.discovery_processing_decision import DiscoveryProcessingDecision



class FileDiscoveryValidator:
    def decide(self, file_path: Path, cfg: DiscoveryFileScanConfig) -> DiscoveryProcessingDecision:
        if file_path is None:
            return DiscoveryProcessingDecision.IGNORED_FORMAT

        if not file_path.is_file():
            return DiscoveryProcessingDecision.IGNORED_FORMAT

        name_lc = file_path.name.lower()
        ext_lc = file_path.suffix.lower()

        if self._matches_exclude(name_lc, ext_lc, cfg):
            return DiscoveryProcessingDecision.IGNORED_FORMAT

        if self._matches_include(name_lc, ext_lc, cfg):
            return DiscoveryProcessingDecision.PROCESSED

        return DiscoveryProcessingDecision.IGNORED_FORMAT

    def _matches_include(self, name_lc: str, ext_lc: str, cfg: DiscoveryFileScanConfig) -> bool:
        if cfg.include_prefixes:
            if name_lc.startswith(tuple(x.lower() for x in cfg.include_prefixes)):
                return True

        if cfg.include_suffixes:
            if any(name_lc.endswith(x.lower()) for x in cfg.include_suffixes):
                return True

        if cfg.include_extensions:
            if ext_lc in tuple(x.lower() for x in cfg.include_extensions):
                return True

        return False

    def _matches_exclude(self, name_lc: str, ext_lc: str, cfg: DiscoveryFileScanConfig) -> bool:
        if cfg.exclude_extensions:
            if ext_lc in tuple(x.lower() for x in cfg.exclude_extensions):
                return True

        if cfg.exclude_suffixes:
            if any(name_lc.endswith(x.lower()) for x in cfg.exclude_suffixes):
                return True

        return False
