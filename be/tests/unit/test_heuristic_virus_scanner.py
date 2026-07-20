from infrastructure.security.heuristic_virus_scanner import HeuristicVirusScanner

_EICAR = (
    r"X5O!P%@AP[4\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
).encode("ascii")


async def test_clean_content_is_clean():
    scanner = HeuristicVirusScanner()
    result = await scanner.scan(b"Just a normal PDF-ish blob of bytes.")
    assert result.is_clean is True
    assert result.signature is None


async def test_eicar_test_file_is_flagged_infected():
    scanner = HeuristicVirusScanner()
    result = await scanner.scan(_EICAR)
    assert result.is_clean is False
    assert result.signature == "EICAR-Test-File"


async def test_eicar_signature_embedded_in_larger_content_is_still_detected():
    scanner = HeuristicVirusScanner()
    content = b"some header bytes\n" + _EICAR + b"\nsome trailer bytes"
    result = await scanner.scan(content)
    assert result.is_clean is False
