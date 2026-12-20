
from enum import Enum


class DiscoveryProcessingDecision(str, Enum):
    PROCESSED = "PROCESSED"
    IGNORED_FORMAT = "IGNORED_FORMAT"
