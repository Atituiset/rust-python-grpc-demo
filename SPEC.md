# Rust-Python gRPC Demo Specification

## Project Overview

- **Project Name**: rust-python-grpc-demo
- **Type**: Multi-service demo (A → B → C data pipeline)
- **Core Functionality**: System A exposes JSON API; System B (FastAPI) fetches from A and serves C (Rust) via gRPC/Protobuf
- **Target Users**: Developers learning Rust/Python interop via gRPC

## Architecture

```
┌─────────────┐     HTTP/JSON      ┌─────────────┐     gRPC/Proto     ┌─────────────┐
│  System A   │ ◄──────────────── │  System B   │ ◄───────────────── │  System C   │
│  (Flask)    │ ─────────────────►│  (FastAPI) │                    │   (Rust)   │
│  :5001      │                   │  :5002      │                    │  :5003      │
└─────────────┘                   └─────────────┘                    └─────────────┘
```

## System Specifications

### System A - JSON API Server

- **Framework**: Python Flask
- **Port**: 5001
- **Endpoints**:
  - `GET /api/data` - Returns sample JSON data
  - `GET /health` - Health check
- **Response Format**:
```json
{
  "items": [
    {"id": 1, "name": "item_one", "value": 100},
    {"id": 2, "name": "item_two", "value": 200}
  ],
  "timestamp": "2026-04-01T00:00:00Z"
}
```

### System B - FastAPI Gateway

- **Framework**: Python FastAPI
- **Port**: 5002
- **HTTP Endpoints** (for testing/monitoring):
  - `GET /health` - Health check
  - `GET /status` - Returns status and last fetched data from A
- **gRPC Service** (for System C):
  - `DataService.GetData` - Returns data fetched from System A
- **Behavior**:
  - Periodically fetches data from System A (every 30 seconds)
  - Caches the latest data in memory
  - Serves cached data to System C via gRPC

### System C - Rust Client

- **Framework**: Rust with Tonic (gRPC client)
- **Port**: 5003 (HTTP debug server)
- **HTTP Endpoints**:
  - `GET /` - Returns the data fetched from B via gRPC
  - `GET /health` - Health check
- **Behavior**:
  - Connects to System B via gRPC
  - Periodically fetches data (every 10 seconds)
  - Exposes a local HTTP endpoint to display the data

### Protocol Buffer Definition

```protobuf
syntax = "proto3";

package data;

message DataItem {
  int32 id = 1;
  string name = 2;
  int32 value = 3;
}

message DataResponse {
  repeated DataItem items = 1;
  string timestamp = 2;
}

message Empty {}

service DataService {
  rpc GetData(Empty) returns (DataResponse);
}
```

## File Structure

```
rust-python-grpc-demo/
├── SPEC.md
├── proto/
│   └── data.proto
├── system_a/
│   ├── app.py
│   └── requirements.txt
├── system_b/
│   ├── app.py
│   ├── requirements.txt
│   └── generated/          # Generated gRPC code
│       ├── __init__.py
│       ├── data_pb2.py
│       ├── data_pb2_grpc.py
│       └── py.typed
├── system_c/
│   ├── Cargo.toml
│   ├── src/
│   │   └── main.rs
│   └── build.rs
└── scripts/
    ├── generate_protos.sh
    └── run_all.sh
```

## Acceptance Criteria

1. System A starts and responds to `/api/data` with valid JSON
2. System B starts, calls A successfully, and exposes gRPC service
3. System C starts, connects to B via gRPC, and displays data
4. All three systems can run independently (or via docker-compose for convenience)
5. Basic unit tests verify core functionality

## Configuration

All services use hardcoded default values for simplicity:
- System A: `http://localhost:5001`
- System B HTTP: `http://localhost:5002`
- System B gRPC: `http://localhost:5002`
- System C HTTP: `http://localhost:5003`

## Dependencies

### System A
- flask

### System B
- fastapi
- uvicorn
- grpcio
- grpcio-tools
- requests

### System C
- tonic
- tonic-build
- prost
- hyper
- tokio
