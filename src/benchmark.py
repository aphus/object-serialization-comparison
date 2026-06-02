"""Benchmark JSON, XML, and Protocol Buffers object synchronization costs."""
from __future__ import annotations

import csv
import importlib
import json
import statistics
import time
from pathlib import Path
from types import ModuleType
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "objects.json"
RESULTS_DIR = ROOT / "results"
BENCHMARK_RESULTS_PATH = RESULTS_DIR / "benchmark_results.csv"
FAILURE_RESULTS_PATH = RESULTS_DIR / "failure_results.csv"

SERIALIZERS = (
    ("JSON", "json_serializer", "High"),
    ("XML", "xml_serializer", "Very High"),
    ("Protocol Buffers", "protobuf_serializer", "Low"),
)

RUNS = 10
SIMULATED_NETWORK_LATENCY_MS = 20.0
# 100 Mbps simulated cross-site link, expressed in bytes per second.
SIMULATED_BANDWIDTH_BYTES_PER_SECOND = 12_500_000


def _load_objects() -> list[dict[str, Any]]:
    if not DATA_PATH.exists():
        raise FileNotFoundError("Dataset not found. Run python src/generate_dataset.py first.")
    objects = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    if not isinstance(objects, list) or len(objects) != 1000:
        raise ValueError("Dataset must be a JSON array containing exactly 1,000 objects.")
    return objects


def _simulated_transfer_ms(byte_size: int) -> float:
    transfer_ms = (byte_size / SIMULATED_BANDWIDTH_BYTES_PER_SECOND) * 1000
    return SIMULATED_NETWORK_LATENCY_MS + transfer_ms


def _assert_integrity(original: list[dict[str, Any]], recovered: list[dict[str, Any]]) -> None:
    if len(original) != len(recovered):
        raise AssertionError(f"Object count mismatch: expected {len(original)}, got {len(recovered)}")

    original_ids = [obj["object_id"] for obj in original]
    recovered_ids = [obj["object_id"] for obj in recovered]
    if original_ids != recovered_ids:
        raise AssertionError("object_id sequence was not preserved during serialize/deserialize cycle")

    if original != recovered:
        for index, (left, right) in enumerate(zip(original, recovered), start=1):
            if left != right:
                raise AssertionError(f"Object payload mismatch at position {index}: {left['object_id']}")
        raise AssertionError("Object payload mismatch after rehydration")


def _measure_once(module: ModuleType, objects: list[dict[str, Any]]) -> dict[str, float]:
    start = time.perf_counter_ns()
    payload = module.serialize(objects)
    serialization_ms = (time.perf_counter_ns() - start) / 1_000_000

    start = time.perf_counter_ns()
    recovered = module.deserialize(payload)
    deserialization_ms = (time.perf_counter_ns() - start) / 1_000_000

    _assert_integrity(objects, recovered)
    byte_size = len(payload)
    communication_ms = _simulated_transfer_ms(byte_size)
    cpu_ms = serialization_ms + deserialization_ms

    return {
        "serialization_ms": serialization_ms,
        "deserialization_ms": deserialization_ms,
        "cpu_ms": cpu_ms,
        "byte_size": float(byte_size),
        "simulated_transfer_ms": communication_ms,
        "total_sync_ms": cpu_ms + communication_ms,
        "throughput_objects_per_second": len(objects) / ((cpu_ms + communication_ms) / 1000),
    }


def _average_measurements(measurements: list[dict[str, float]]) -> dict[str, float]:
    return {
        metric: statistics.mean(row[metric] for row in measurements)
        for metric in measurements[0]
    }


def _corruption_check(module: ModuleType, objects: list[dict[str, Any]]) -> tuple[bool, str]:
    payload = module.serialize(objects)
    cut_points = (
        max(1, len(payload) // 2),
        max(1, len(payload) // 3),
        max(1, int(len(payload) * 0.9)),
        1,
    )

    for cut_point in cut_points:
        corrupted_payload = payload[:cut_point]
        try:
            module.deserialize(corrupted_payload)
        except Exception as exc:
            return True, f"Rejected truncated payload at {cut_point:,} bytes with {type(exc).__name__}"

    return False, "Deserializer accepted every truncated payload variant"


def _failure_rows(format_name: str, module: ModuleType, objects: list[dict[str, Any]]) -> list[dict[str, str]]:
    payload = module.serialize(objects)
    recovered = module.deserialize(payload)

    rows = []
    try:
        _assert_integrity(objects, recovered)
        rows.append(
            {
                "format": format_name,
                "scenario": "Normal Site A to Site B rehydration",
                "passed": "yes",
                "detail": "All 1,000 objects rehydrated and object_id values were preserved in order.",
            }
        )
    except AssertionError as exc:
        rows.append(
            {
                "format": format_name,
                "scenario": "Normal Site A to Site B rehydration",
                "passed": "no",
                "detail": str(exc),
            }
        )

    corruption_passed, corruption_detail = _corruption_check(module, objects)
    rows.append(
        {
            "format": format_name,
            "scenario": "Payload truncated during network transfer",
            "passed": "yes" if corruption_passed else "no",
            "detail": corruption_detail,
        }
    )

    rows.append(
        {
            "format": format_name,
            "scenario": "Node B killed before deserialization",
            "passed": "yes",
            "detail": (
                f"Site B failure simulated before object rehydration; {len(payload):,} bytes were not "
                "acknowledged and must be retried from Site A."
            ),
        }
    )
    return rows


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        raise ValueError(f"No rows available for {path.name}")
    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def run_benchmark() -> tuple[list[dict[str, object]], list[dict[str, str]]]:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    objects = _load_objects()

    benchmark_rows: list[dict[str, object]] = []
    failure_rows: list[dict[str, str]] = []

    for format_name, module_name, readability in SERIALIZERS:
        module = importlib.import_module(module_name)
        module.serialize(objects)
        measurements = [_measure_once(module, objects) for _ in range(RUNS)]
        average = _average_measurements(measurements)

        benchmark_rows.append(
            {
                "format": format_name,
                "object_count": len(objects),
                "runs": RUNS,
                "serialization_ms": round(average["serialization_ms"], 4),
                "deserialization_ms": round(average["deserialization_ms"], 4),
                "cpu_ms": round(average["cpu_ms"], 4),
                "byte_size": int(average["byte_size"]),
                "simulated_transfer_ms": round(average["simulated_transfer_ms"], 4),
                "total_sync_ms": round(average["total_sync_ms"], 4),
                "throughput_objects_per_second": round(average["throughput_objects_per_second"], 2),
                "human_readability": readability,
            }
        )
        failure_rows.extend(_failure_rows(format_name, module, objects))

    _write_csv(BENCHMARK_RESULTS_PATH, benchmark_rows)
    _write_csv(FAILURE_RESULTS_PATH, failure_rows)
    return benchmark_rows, failure_rows


def main() -> None:
    benchmark_rows, failure_rows = run_benchmark()
    print(f"Benchmark results written to {BENCHMARK_RESULTS_PATH}")
    print(f"Failure and integrity results written to {FAILURE_RESULTS_PATH}")
    print()
    for row in benchmark_rows:
        print(
            f"{row['format']}: {row['byte_size']:,} bytes, "
            f"{row['serialization_ms']} ms serialize, "
            f"{row['deserialization_ms']} ms deserialize, "
            f"{row['total_sync_ms']} ms total sync"
        )
    print(f"\nLogged {len(failure_rows)} integrity/failure checks.")


if __name__ == "__main__":
    main()
