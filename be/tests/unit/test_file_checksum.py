import hashlib

from domain.services.file_checksum import compute_sha256


def test_matches_hashlib_directly():
    content = b"Hello, AEGO."
    assert compute_sha256(content) == hashlib.sha256(content).hexdigest()


def test_different_content_gives_different_checksum():
    assert compute_sha256(b"a") != compute_sha256(b"b")


def test_same_content_gives_same_checksum():
    assert compute_sha256(b"same") == compute_sha256(b"same")


def test_empty_content():
    assert compute_sha256(b"") == hashlib.sha256(b"").hexdigest()
