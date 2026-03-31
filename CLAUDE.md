# Rust-Python gRPC Demo

## Project Overview

Multi-service demo with A → B → C data pipeline. System A exposes JSON API, System B (FastAPI) fetches from A and serves System C (Rust) via gRPC/Protobuf.

## Architecture

```
┌─────────────┐     HTTP/JSON      ┌─────────────┐     gRPC/Proto     ┌─────────────┐
│  System A   │ ◄──────────────── │  System B   │ ◄───────────────── │  System C   │
│  (Flask)    │ ─────────────────►│  (FastAPI) │                    │   (Rust)   │
│  :5001      │                   │  :5002 HTTP │                    │  :5003 gRPC│
│             │                   │  :5003 gRPC│                    │            │
└─────────────┘                   └─────────────┘                    └─────────────┘
```

## Ports

- **System A**: HTTP :5001 (Flask JSON API)
- **System B**: HTTP :5002 (FastAPI) + gRPC :5003
- **System C**: Connects to B via gRPC :5003

## Running Services

```bash
# System A
uv run --with flask python system_a/app.py

# System B
uv run --with fastapi --with "uvicorn[standard]" --with grpcio --with grpcio-tools --with requests --with pydantic --with protobuf python system_b/app.py

# System C
cd system_c && cargo run
```

## Key Files

- `proto/data.proto` - Protobuf definitions shared between B and C
- `system_a/app.py` - Flask JSON API server
- `system_b/app.py` - FastAPI + gRPC server (bridges A and C)
- `system_c/src/main.rs` - Rust gRPC client
- `system_c/src/generated/data.rs` - Manually written proto implementation (avoiding build.rs protoc dependency)

## Tech Stack

- **A**: Python 3.12, Flask
- **B**: Python 3.12, FastAPI, grpcio, grpcio-tools
- **C**: Rust, tonic 0.11, prost 0.12

## Notes

- System B runs gRPC on port 5003 (separate from HTTP port 5002) because FastAPI/uvicorn and gRPC cannot share the same port
- System C uses manually written proto code in `src/generated/data.rs` instead of build.rs with protoc (protoc not reliably available)
- Python proto files in `system_b/generated/` are generated using `grpc_tools.protoc`
