from pathlib import Path

_ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".pdf"}

# Leading bytes that a real file of each extension must start with.
_MAGIC_PREFIXES = {
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".pdf": (b"%PDF-",),
}


def validate_upload(filename: str, content: bytes, max_bytes: int) -> str:
    """Validate an in-memory upload and return the safe base filename.

    Rejects traversal names, empty files, oversized files, disallowed
    extensions, and content whose magic bytes do not match the extension.
    """
    name = filename.strip()
    if not name or name != Path(name).name or ".." in Path(name).parts:
        raise ValueError("Invalid filename")
    extension = Path(name).suffix.lower()
    if extension not in _ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type")
    if not content:
        raise ValueError("File is empty")
    if len(content) > max_bytes:
        raise ValueError("File is too large")
    if not content.startswith(_MAGIC_PREFIXES[extension]):
        raise ValueError("File content does not match its type")
    return name


def safe_fixture_path(root: Path, name: str) -> Path:
    """Resolve a fixture name inside ``root``, rejecting absolute or escaping paths."""
    root = root.resolve()
    candidate = Path(name)
    if candidate.is_absolute() or name != candidate.name or ".." in candidate.parts:
        raise ValueError("Invalid fixture name")
    resolved = (root / candidate).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("Invalid fixture name")
    return resolved
