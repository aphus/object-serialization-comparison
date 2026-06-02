"""JSON serializer for the cross-platform sync benchmark."""
from __future__ import annotations

import json
from typing import Any


def serialize(objects: list[dict[str, Any]]) -> bytes:
    """Serialize objects to compact UTF-8 JSON bytes."""
    return json.dumps(objects, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def deserialize(payload: bytes) -> list[dict[str, Any]]:
    """Rehydrate objects from UTF-8 JSON bytes."""
    decoded = json.loads(payload.decode("utf-8"))
    if not isinstance(decoded, list):
        raise ValueError("JSON payload must contain a top-level object array")
    return decoded
