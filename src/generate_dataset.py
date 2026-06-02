"""Generate a deterministic mixed-type dataset for cross-platform sync tests."""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DATA_PATH = DATA_DIR / "objects.json"

OBJECT_COUNT = 1000
RANDOM_SEED = 42

CATEGORIES = ("Finance", "Travel", "Retail", "Education", "Logistics")
SITES = ("Node-A", "Node-B", "Node-C")
TAGS = (
    "sync",
    "distributed",
    "object",
    "cross-platform",
    "benchmark",
    "mobile",
    "cloud",
    "rehydration",
)
ACTIONS = ("created", "validated", "replicated", "acknowledged")


def build_object(index: int) -> dict[str, Any]:
    """Build one object containing strings, ints, floats, nested lists, and metadata."""
    tag_count = random.randint(2, 5)
    ratings = [round(random.uniform(1.0, 5.0), 2) for _ in range(4)]
    history = [
        {
            "step": step,
            "action": ACTIONS[(index + step) % len(ACTIONS)],
            "value": round(random.uniform(10.0, 500.0), 3),
        }
        for step in range(1, 4)
    ]

    return {
        "object_id": f"OBJ-{index:04d}",
        "name": f"CrossPlatformObject-{index:04d}",
        "category": CATEGORIES[index % len(CATEGORIES)],
        "quantity": random.randint(1, 10_000),
        "price": round(random.uniform(1.0, 2_500.0), 2),
        "ratings": ratings,
        "tags": random.sample(TAGS, k=tag_count),
        "metadata": {
            "site": SITES[index % len(SITES)],
            "version": 1 + (index % 12),
            "active": index % 9 != 0,
        },
        "history": history,
    }


def generate_dataset(count: int = OBJECT_COUNT) -> list[dict[str, Any]]:
    """Return the same dataset on every run."""
    random.seed(RANDOM_SEED)
    return [build_object(index) for index in range(1, count + 1)]


def write_dataset(objects: list[dict[str, Any]], path: Path = DATA_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(objects, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    objects = generate_dataset()
    write_dataset(objects)
    print(f"Generated {len(objects):,} objects at {DATA_PATH}")


if __name__ == "__main__":
    main()
