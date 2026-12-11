from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

"""Canonical JSON hashing utilities for the project file.

This module provides the ONLY allowed way to canonicalize data for hashing.
No json.dumps followed by hashlib.sha256 anywhere else in project/ that
produces a hash. Other modules may json.dumps for non-hash purposes — but
they must use the same canonical form if the output is diffable.
"""


def _default_serializer(obj: Any) -> Any:
    """Default serializer for json.dumps that handles common types."""
    if isinstance(obj, datetime):
        # ISO 8601 with "Z" suffix for UTC
        if obj.tzinfo is None:
            return obj.isoformat() + "Z"
        return obj.isoformat().replace("+00:00", "Z")
    if isinstance(obj, Path):
        return str(obj)
    if isinstance(obj, Enum):
        return obj.value
    if is_dataclass(obj) and not isinstance(obj, type):
        return asdict(obj)
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def canonical_json_bytes(obj: Any) -> bytes:
    """Serialize an object to canonical JSON bytes for hashing.

    The canonical form is:
    - sort_keys=True for deterministic key ordering
    - indent=2 for readability
    - ensure_ascii=False for UTF-8
    - trailing newline at EOF (POSIX-friendly; keeps diffs clean)
    - custom serializer for datetime, Path, Enum, dataclasses

    Args:
        obj: The object to serialize (must be JSON-serializable via _default_serializer).

    Returns:
        UTF-8 encoded bytes of the canonical JSON representation.
    """
    json_str = json.dumps(
        obj,
        sort_keys=True,
        indent=2,
        ensure_ascii=False,
        default=_default_serializer,
    )
    # Ensure trailing newline
    if not json_str.endswith("\n"):
        json_str += "\n"
    return json_str.encode("utf-8")


def sha256_of_bytes(data: bytes) -> str:
    """Compute SHA-256 hex digest of bytes.

    Args:
        data: Input bytes.

    Returns:
        64-character lowercase hex digest.
    """
    return hashlib.sha256(data).hexdigest()


def sha256_of_json(obj: Any) -> str:
    """Compute SHA-256 hash of an object's canonical JSON representation.

    Args:
        obj: The object to hash.

    Returns:
        64-character lowercase hex digest.
    """
    return sha256_of_bytes(canonical_json_bytes(obj))


def sha256_of_file(path: Path) -> str:
    """Compute SHA-256 hash of a file by streaming bytes.

    Args:
        path: Path to the file.

    Returns:
        64-character lowercase hex digest.

    Raises:
        FileNotFoundError: If the file does not exist.
        IOError: If the file cannot be read.
    """
    hasher = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()
