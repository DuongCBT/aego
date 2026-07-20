from domain.repositories.virus_scanner import ScanResult, VirusScanner

# The EICAR Standard Anti-Virus Test File: a publicly documented, universally
# recognized test string every real antivirus engine is designed to flag.
# It is not malware - it exists specifically so integrators can test a
# scanning pipeline end-to-end without handling live malicious code.
_EICAR_SIGNATURE = (
    r"X5O!P%@AP[4\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
).encode("ascii")

_ENGINE_NAME = "heuristic-v1"


class HeuristicVirusScanner(VirusScanner):
    """v1 implementation. NOT a substitute for a real antivirus engine - it
    has no malware signature database and cannot detect real threats. It
    reliably detects exactly one thing: the EICAR test file above, which is
    enough to exercise and demonstrate the INFECTED code path honestly,
    without pretending to catch malware this codebase has no way to
    identify.

    Production upgrade path: implement VirusScanner against a ClamAV daemon
    (clamd TCP protocol) or a cloud AV API (e.g. VirusTotal) - swap this one
    class, nothing above the port changes (docs/07-security/01-security-
    model.md §17 'Virus scanned')."""

    async def scan(self, content: bytes) -> ScanResult:
        if _EICAR_SIGNATURE in content:
            return ScanResult(is_clean=False, engine=_ENGINE_NAME, signature="EICAR-Test-File")
        return ScanResult(is_clean=True, engine=_ENGINE_NAME)
