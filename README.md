# Object Serialization Comparison: Cross-Platform Sync

This project compares the cost of moving the same distributed object collection between two simulated sites using JSON, XML, and Protocol Buffers. It was built for Category 9, Distributed Object Management, and focuses on the trade-off between human-readable object formats and high-throughput network synchronization.

The benchmark creates a deterministic 1,000-object dataset with mixed data types: strings, integers, floats, nested lists, a `metadata` dictionary, a `tags` list, and an `object_id` that must survive every serialize/deserialize cycle. Site A serializes the object array, the benchmark simulates network transfer cost, and Site B rehydrates the objects.

## Setup

Use Python 3.9 or newer.

```bash
pip install -r requirements.txt
```

The Protocol Buffers Python module is generated from `proto/sync_object.proto`. `src/run_all.py` performs this compilation automatically before importing the Protobuf serializer. To compile it manually from the repository root, run:

```bash
python -m grpc_tools.protoc -I./proto --python_out=./src ./proto/sync_object.proto
```

## How To Run

From the repository root:

```bash
python src/run_all.py
```

This command compiles the `.proto` file, generates the dataset, runs the benchmark, runs integrity/failure checks, and creates charts.

## Output Files

After `python src/run_all.py`, the project produces:

- `data/objects.json`: deterministic 1,000-object dataset generated with `random.seed(42)`.
- `src/sync_object_pb2.py`: generated Protocol Buffers Python code.
- `results/benchmark_results.csv`: timing, payload size, simulated communication cost, total sync cost, throughput, and readability level for each format.
- `results/failure_results.csv`: proof that object IDs are preserved, corrupted payloads are rejected, and a simulated Node B failure is logged.
- `results/serialization_time.png`: serialization CPU cost comparison.
- `results/deserialization_time.png`: object rehydration CPU cost comparison.
- `results/byte_size.png`: network payload size comparison.
- `results/total_sync_time.png`: end-to-end Site A to Site B sync cost comparison.

## Project Structure

```text
object-serialization-comparison/
  data/
    objects.json
  docs/
    analysis_report.md
    design_document.md
    project_proposal.md
  proto/
    sync_object.proto
  results/
    benchmark_results.csv
    failure_results.csv
    serialization_time.png
    deserialization_time.png
    byte_size.png
    total_sync_time.png
  src/
    benchmark.py
    generate_dataset.py
    json_serializer.py
    plot_results.py
    protobuf_serializer.py
    run_all.py
    sync_object_pb2.py
```

## Analysis Summary

JSON is human-readable and easy to debug across platforms. Its field names are repeated for every object, so it is larger than Protobuf, but it usually gives moderate serialization and deserialization speed. JSON is useful when developer inspection, API compatibility, and simple tooling matter.

XML is the most verbose format because every value is wrapped in opening and closing tags. It is highly human-readable and schema-friendly, but in this benchmark it is expected to have the largest byte size and the slowest CPU performance. XML increases both object serialization cost and object rehydration cost.

Protocol Buffers is binary, compact, and schema-driven. It is not human-readable without tooling, but it normally produces the smallest payload and fastest total sync time. For Cross-Platform Sync in distributed systems, Protobuf is usually the best transport format because it reduces network bytes and CPU overhead during repeated object movement.

Using the Özsu and Valduriez distributed query cost model:

```text
Total_Cost = CPU + I/O + Communication
```

serialization and deserialization are CPU costs, reading and writing result files are I/O costs, and payload byte size controls Communication cost. Protobuf minimizes Communication cost by reducing byte size, and it often lowers CPU cost as well. The trade-off is loss of direct human readability, so the best engineering choice depends on whether operational throughput or manual inspectability is more important.

## Failure Scenario For Proof Video

A suggested 3-5 minute demonstration:

1. Show `proto/sync_object.proto`, the serializers, and the dataset schema.
2. Run `python src/run_all.py`.
3. Open `data/objects.json` and show `object_id`, `metadata`, `tags`, and `history`.
4. Open `results/benchmark_results.csv` and compare byte size plus total sync time.
5. Open `results/failure_results.csv` and explain the simulated cases: normal rehydration, truncated network payload, and "Node B killed before deserialization."
6. Open the PNG charts in `results/` and conclude that Protobuf gives the best network throughput while JSON/XML provide better human readability.
