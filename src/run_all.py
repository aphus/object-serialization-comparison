"""Run the complete cross-platform sync benchmark workflow."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTO_PATH = ROOT / "proto" / "sync_object.proto"
GENERATED_PROTO_PATH = ROOT / "src" / "sync_object_pb2.py"
MANUAL_PROTOC_COMMAND = (
    "python -m grpc_tools.protoc -I./proto --python_out=./src ./proto/sync_object.proto"
)


def compile_proto() -> None:
    command = [
        sys.executable,
        "-m",
        "grpc_tools.protoc",
        "-I./proto",
        "--python_out=./src",
        "./proto/sync_object.proto",
    ]
    print("\n=== Compiling Protocol Buffers schema ===", flush=True)
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)

    if result.returncode != 0:
        print("Protocol Buffers compilation failed.", file=sys.stderr)
        if result.stdout:
            print(result.stdout, file=sys.stderr)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        print("Install dependencies with: pip install -r requirements.txt", file=sys.stderr)
        print(f"Manual command from the repo root: {MANUAL_PROTOC_COMMAND}", file=sys.stderr)
        raise SystemExit(result.returncode)

    if not GENERATED_PROTO_PATH.exists():
        print(f"Expected generated file was not created: {GENERATED_PROTO_PATH}", file=sys.stderr)
        print(f"Manual command from the repo root: {MANUAL_PROTOC_COMMAND}", file=sys.stderr)
        raise SystemExit(1)

    print(f"Generated {GENERATED_PROTO_PATH.relative_to(ROOT)} from {PROTO_PATH.relative_to(ROOT)}", flush=True)


def run_script(script_name: str) -> None:
    print(f"\n=== Running {script_name} ===", flush=True)
    subprocess.run([sys.executable, str(ROOT / "src" / script_name)], cwd=ROOT, check=True)


def main() -> None:
    compile_proto()
    run_script("generate_dataset.py")
    run_script("benchmark.py")
    run_script("plot_results.py")
    print("\nAll deliverables generated successfully.", flush=True)


if __name__ == "__main__":
    main()
