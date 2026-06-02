"""Protocol Buffers serializer for the cross-platform sync benchmark."""
from __future__ import annotations

from typing import Any

try:
    import sync_object_pb2
except ModuleNotFoundError as exc:
    raise RuntimeError(
        "Generated file src/sync_object_pb2.py was not found. "
        "Run this command from the repository root: "
        "python -m grpc_tools.protoc -I./proto --python_out=./src ./proto/sync_object.proto"
    ) from exc


def _fill_object(message: sync_object_pb2.SyncObject, obj: dict[str, Any]) -> None:
    message.object_id = str(obj["object_id"])
    message.name = str(obj["name"])
    message.category = str(obj["category"])
    message.quantity = int(obj["quantity"])
    message.price = float(obj["price"])
    message.ratings.extend(float(value) for value in obj["ratings"])
    message.tags.extend(str(value) for value in obj["tags"])

    message.metadata.site = str(obj["metadata"]["site"])
    message.metadata.version = int(obj["metadata"]["version"])
    message.metadata.active = bool(obj["metadata"]["active"])

    for history_item in obj["history"]:
        entry = message.history.add()
        entry.step = int(history_item["step"])
        entry.action = str(history_item["action"])
        entry.value = float(history_item["value"])


def _message_to_dict(message: sync_object_pb2.SyncObject) -> dict[str, Any]:
    return {
        "object_id": message.object_id,
        "name": message.name,
        "category": message.category,
        "quantity": message.quantity,
        "price": message.price,
        "ratings": list(message.ratings),
        "tags": list(message.tags),
        "metadata": {
            "site": message.metadata.site,
            "version": message.metadata.version,
            "active": message.metadata.active,
        },
        "history": [
            {
                "step": entry.step,
                "action": entry.action,
                "value": entry.value,
            }
            for entry in message.history
        ],
    }


def serialize(objects: list[dict[str, Any]]) -> bytes:
    """Serialize objects to compact Protocol Buffers binary bytes."""
    object_list = sync_object_pb2.SyncObjectList()
    for obj in objects:
        _fill_object(object_list.objects.add(), obj)
    return object_list.SerializeToString()


def deserialize(payload: bytes) -> list[dict[str, Any]]:
    """Rehydrate objects from Protocol Buffers binary bytes."""
    object_list = sync_object_pb2.SyncObjectList()
    object_list.ParseFromString(payload)
    return [_message_to_dict(obj) for obj in object_list.objects]
