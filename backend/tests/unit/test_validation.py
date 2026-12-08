from pathlib import Path
from types import SimpleNamespace

import pytest
from starlette.requests import Request

from app.core.config import Settings
from app.core.proxy import client_ip
from app.services.upload_validation import safe_fixture_path, validate_upload

PNG = b"\x89PNG\r\n\x1a\n" + b"payload"
JPEG = b"\xff\xd8\xff\xe0" + b"payload"
PDF = b"%PDF-1.7\n" + b"payload"


def test_validate_upload_accepts_allowed_types():
    assert validate_upload("photo.png", PNG, max_bytes=1000) == "photo.png"
    assert validate_upload("photo.JPG", JPEG, max_bytes=1000) == "photo.JPG"
    assert validate_upload("doc.jpeg", JPEG, max_bytes=1000) == "doc.jpeg"
    assert validate_upload("doc.pdf", PDF, max_bytes=1000) == "doc.pdf"


@pytest.mark.parametrize(
    "filename, content",
    [
        ("notes.txt", b"hello"),
        ("photo.png.exe", PNG),
        ("../photo.png", PNG),
        ("..\\photo.png", PNG),
        ("dir/photo.png", PNG),
        ("empty.png", b""),
        ("fake.png", b"this is not a png"),
        ("fake.pdf", PNG),
    ],
)
def test_validate_upload_rejects_bad_input(filename, content):
    with pytest.raises(ValueError):
        validate_upload(filename, content, max_bytes=1000)


def test_validate_upload_rejects_oversized():
    with pytest.raises(ValueError):
        validate_upload("photo.png", PNG, max_bytes=len(PNG) - 1)


def test_safe_fixture_path_resolves_inside_root(tmp_path: Path):
    target = tmp_path / "README.txt"
    target.write_text("hello")
    assert safe_fixture_path(tmp_path, "README.txt") == target.resolve()


@pytest.mark.parametrize("name", ["../outside.txt", "..\\outside.txt", "sub/../outside.txt"])
def test_safe_fixture_path_rejects_traversal(tmp_path: Path, name):
    with pytest.raises(ValueError):
        safe_fixture_path(tmp_path, name)


def test_safe_fixture_path_rejects_absolute(tmp_path: Path):
    with pytest.raises(ValueError):
        safe_fixture_path(tmp_path, str(tmp_path / "README.txt"))


def _request(xff: str | None, trust: bool) -> Request:
    headers = [(b"x-forwarded-for", xff.encode())] if xff else []
    scope = {
        "type": "http",
        "headers": headers,
        "client": ("10.0.0.5", 1234),
        "app": SimpleNamespace(state=SimpleNamespace(settings=Settings(trust_proxy_headers=trust))),
    }
    return Request(scope)


def test_client_ip_ignores_forwarded_header_by_default():
    assert client_ip(_request("198.51.100.7", trust=False)) == "10.0.0.5"


def test_client_ip_uses_rightmost_hop_when_trusted():
    # One trusted App Gateway hop appends the real caller on the right; earlier
    # entries are client-supplied and spoofable.
    assert client_ip(_request("1.2.3.4, 198.51.100.7", trust=True)) == "198.51.100.7"


def test_client_ip_falls_back_when_trusted_without_header():
    assert client_ip(_request(None, trust=True)) == "10.0.0.5"
