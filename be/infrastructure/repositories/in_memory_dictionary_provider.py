from domain.repositories.dictionary_provider import DictionaryProvider

# Starter set covering the examples used across the docs/fe prototype
# (restricted terms, profanity). Workspace-managed dictionaries (CRUD, DB
# storage) are a natural follow-up once that requirement is scoped.
_BUILTIN_DICTIONARIES: dict[str, frozenset[str]] = {
    "restricted-terms": frozenset({"confidential", "internal-only", "do-not-distribute"}),
    "profanity-en": frozenset({"damn", "hell"}),
}


class InMemoryDictionaryProvider(DictionaryProvider):
    def __init__(self, extra: dict[str, frozenset[str]] | None = None) -> None:
        self._dictionaries = {**_BUILTIN_DICTIONARIES, **(extra or {})}

    async def get_terms(self, name: str) -> frozenset[str] | None:
        return self._dictionaries.get(name)

    def list_names(self) -> list[str]:
        return sorted(self._dictionaries.keys())
