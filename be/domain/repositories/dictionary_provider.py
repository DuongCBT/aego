from abc import ABC, abstractmethod


class DictionaryProvider(ABC):
    """Source of named term-lists for DICTIONARY conditions (docs domain
    model doesn't fix a specific list — dictionaries are tenant-maintained,
    unlike the built-in SENSITIVE_DATA patterns)."""

    @abstractmethod
    async def get_terms(self, name: str) -> frozenset[str] | None:
        """Returns None if no dictionary is registered under `name`."""
