from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class ScanResult:
    is_clean: bool
    engine: str
    signature: str | None = None  # set when is_clean is False


class VirusScanner(ABC):
    """Port over Virus Scan (docs/07-security/01-security-model.md §17).
    Swappable: infrastructure/security/heuristic_virus_scanner.py is the v1
    implementation (EICAR test-signature detection + extension/mimetype
    denylist) - a real engine (ClamAV daemon, VirusTotal API) can implement
    this same port without touching application code."""

    @abstractmethod
    async def scan(self, content: bytes) -> ScanResult: ...
