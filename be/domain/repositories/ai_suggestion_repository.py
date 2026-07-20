from abc import ABC, abstractmethod

from domain.entities.ai import AISuggestion


class AISuggestionRepository(ABC):
    @abstractmethod
    async def add(self, suggestion: AISuggestion) -> AISuggestion:
        """Returns the suggestion with `id` populated."""

    @abstractmethod
    async def get_by_id(self, suggestion_id: str) -> AISuggestion | None: ...

    @abstractmethod
    async def list_by_policy_version(self, policy_version_id: str) -> list[AISuggestion]: ...

    @abstractmethod
    async def update(self, suggestion: AISuggestion) -> None: ...
