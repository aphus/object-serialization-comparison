"""XML serializer for the cross-platform sync benchmark."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any


def _append_text(parent: ET.Element, tag: str, value: object) -> ET.Element:
    child = ET.SubElement(parent, tag)
    child.text = str(value).lower() if isinstance(value, bool) else str(value)
    return child


def serialize(objects: list[dict[str, Any]]) -> bytes:
    """Serialize objects to UTF-8 XML bytes."""
    root = ET.Element("SyncObjectList")

    for obj in objects:
        item = ET.SubElement(root, "SyncObject")
        _append_text(item, "object_id", obj["object_id"])
        _append_text(item, "name", obj["name"])
        _append_text(item, "category", obj["category"])
        _append_text(item, "quantity", obj["quantity"])
        _append_text(item, "price", obj["price"])

        ratings = ET.SubElement(item, "ratings")
        for rating in obj["ratings"]:
            _append_text(ratings, "rating", rating)

        tags = ET.SubElement(item, "tags")
        for tag in obj["tags"]:
            _append_text(tags, "tag", tag)

        metadata = ET.SubElement(item, "metadata")
        _append_text(metadata, "site", obj["metadata"]["site"])
        _append_text(metadata, "version", obj["metadata"]["version"])
        _append_text(metadata, "active", obj["metadata"]["active"])

        history = ET.SubElement(item, "history")
        for entry_data in obj["history"]:
            entry = ET.SubElement(history, "entry")
            _append_text(entry, "step", entry_data["step"])
            _append_text(entry, "action", entry_data["action"])
            _append_text(entry, "value", entry_data["value"])

    return ET.tostring(root, encoding="utf-8", xml_declaration=True, short_empty_elements=False)


def _required_child(parent: ET.Element, tag: str) -> ET.Element:
    child = parent.find(tag)
    if child is None:
        raise ValueError(f"Malformed XML payload: missing <{tag}>")
    return child


def _required_text(parent: ET.Element, tag: str) -> str:
    child = _required_child(parent, tag)
    if child.text is None:
        raise ValueError(f"Malformed XML payload: empty <{tag}>")
    return child.text


def _element_text(element: ET.Element, label: str) -> str:
    if element.text is None:
        raise ValueError(f"Malformed XML payload: empty <{label}>")
    return element.text


def _parse_bool(value: str) -> bool:
    if value == "true":
        return True
    if value == "false":
        return False
    raise ValueError(f"Malformed XML payload: invalid boolean value {value!r}")


def deserialize(payload: bytes) -> list[dict[str, Any]]:
    """Rehydrate objects from UTF-8 XML bytes."""
    root = ET.fromstring(payload)
    if root.tag != "SyncObjectList":
        raise ValueError("XML payload must contain a <SyncObjectList> root")

    objects: list[dict[str, Any]] = []
    for item in root.findall("SyncObject"):
        ratings = _required_child(item, "ratings")
        tags = _required_child(item, "tags")
        metadata = _required_child(item, "metadata")
        history = _required_child(item, "history")

        objects.append(
            {
                "object_id": _required_text(item, "object_id"),
                "name": _required_text(item, "name"),
                "category": _required_text(item, "category"),
                "quantity": int(_required_text(item, "quantity")),
                "price": float(_required_text(item, "price")),
                "ratings": [float(_element_text(rating, "rating")) for rating in ratings.findall("rating")],
                "tags": [_element_text(tag, "tag") for tag in tags.findall("tag")],
                "metadata": {
                    "site": _required_text(metadata, "site"),
                    "version": int(_required_text(metadata, "version")),
                    "active": _parse_bool(_required_text(metadata, "active")),
                },
                "history": [
                    {
                        "step": int(_required_text(entry, "step")),
                        "action": _required_text(entry, "action"),
                        "value": float(_required_text(entry, "value")),
                    }
                    for entry in history.findall("entry")
                ],
            }
        )

    return objects
