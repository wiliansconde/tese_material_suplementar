from __future__ import annotations


class CoreError(Exception):
    pass


class ValidationError(CoreError):
    pass


class CatalogNotFoundError(CoreError):
    pass


class CatalogSchemaError(CoreError):
    pass


class QueueSchemaError(CoreError):
    pass


class InstrumentLoadError(CoreError):
    pass


class PartitioningError(CoreError):
    pass
