# Rust-Python gRPC Demo

## Project Overview

Multi-service demo with A → B → C data pipeline. System A exposes JSON API, System B (FastAPI + gRPC) fetches from A and serves System C (Rust) via gRPC/Protobuf.

## Architecture

```
┌─────────────┐     HTTP/JSON      ┌─────────────┐     gRPC/Proto     ┌─────────────┐
│  System A   │ ─────────────────►│  System B   │◄────────────────── │  System C   │
│  (Flask)    │    GET /api/data  │ (FastAPI)  │                     │   (Rust)   │
│  :5001      │                   │ HTTP :5002 │                     │ gRPC client│
│             │                   │ gRPC :5003 │                     │            │
└─────────────┘                   └─────────────┘                     └─────────────┘
```

## Services

### System A - Flask JSON API (Port 5001)
- **File**: `system_a/app.py`
- **Purpose**: Static JSON data source
- **Endpoint**: `GET /api/data` returns hardcoded sample data with 3 items

### System B - FastAPI + gRPC Server (Ports 5002, 5003)
- **File**: `system_b/app.py`
- **Purpose**: Bridges System A and System C; caches data from A and serves via both HTTP and gRPC
- **HTTP Endpoints** (port 5002):
  - `GET /health` - Health check
  - `GET /api/data` - Returns cached data from System A (Pydantic response)
  - `GET /status` - Cache status and configuration
- **gRPC Service** (port 5003):
  - `DataService.GetData(Empty) -> DataResponse` - Returns cached data for Rust client
- **Shared Components**:
  - `ApiService` class - unified service layer used by both FastAPI and gRPC
  - Background cache refresh every 30 seconds from System A

### System C - Rust gRPC Client
- **Files**: `system_c/src/main.rs`, `system_c/src/generated/mod.rs`, `system_c/build.rs`
- **Purpose**: Connects to System B's gRPC service, fetches data every 10 seconds
- **Proto**: Auto-generated via `tonic-build` from `proto/data.proto` (requires `protoc` at build time)

## Ports

| Service | Port | Protocol | Role |
|---------|------|----------|------|
| System A | 5001 | HTTP | JSON data source |
| System B | 5002 | HTTP (FastAPI) | REST API |
| System B | 5003 | gRPC | gRPC service |
| System C | - | - | gRPC client only |

## Proto Definition

**File**: `proto/data.proto`

```protobuf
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
- `system_b/app.py` - FastAPI + gRPC server (unified ApiService)
- `system_b/generated/` - Python protobuf/gRPC generated code
- `system_c/src/main.rs` - Rust gRPC client entry point
- `system_c/src/generated/mod.rs` - Rust lib exposing auto-generated proto code
- `system_c/build.rs` - Builds proto files via `tonic-build`

## Tech Stack

- **A**: Python 3.12, Flask
- **B**: Python 3.12, FastAPI, grpcio, grpcio-tools, Pydantic
- **C**: Rust, tonic 0.11, prost 0.12, tokio

## Data Flow

1. System B starts → fetches data from A → caches in memory
2. System B starts background thread → refreshes cache every 30s
3. System C connects to B via gRPC → calls `GetData` every 10s → prints results
4. FastAPI endpoint `GET /api/data` serves same data via HTTP for testing

## Notes

- System B uses separate ports (5002 HTTP, 5003 gRPC) because FastAPI/uvicorn and gRPC cannot share a port
- System C uses `tonic-build` to auto-generate proto code from `proto/data.proto` (requires `protoc`)
- Python proto files in `system_b/generated/` are generated using `grpc_tools.protoc`

## VS Code Setup

### Code Navigation (Go to Definition)

This multi-language project requires VS Code configuration for proper code navigation:

1. Create `.vscode/settings.json`:
```json
{
  "rust-analyzer.cargo.loadOutDirsFromCheck": true,
  "python.analysis.typeCheckingMode": "basic",
  "go.languageServer": "gopls"
}
```

2. Regenerate Python proto files for navigation:
```bash
cd system_b
python3 -m pip install --break-system-packages grpcio-tools
python3 -m grpc_tools.protoc -I../proto --python_out=generated --pyi_out=generated --grpc_python_out=generated ../proto/data.proto
touch generated/__init__.py
touch generated/py.typed
```

3. Open project: `cd /path/to/project && code .`

### Debugging

Create `.vscode/launch.json` for debugging all three services.

## Testing

### 运行所有测试

```bash
# Python 单元测试
uv run --with pytest --with flask pytest system_a/test_app.py -v
uv run --with pytest --with fastapi --with httpx --with grpcio --with grpcio-tools --with requests --with pydantic --with protobuf pytest system_b/test_app.py -v

# Python 联动测试（需先启动 A 和 B 服务）
uv run --with pytest --with flask --with fastapi --with httpx --with grpcio --with grpcio-tools --with requests --with pydantic --with protobuf pytest tests/test_integration.py -v

# Rust 测试
cd system_c && cargo test && cargo run
```

### 测试说明

| 测试文件 | 测试内容 |
|---------|---------|
| `system_a/test_app.py` | System A Flask API 测试 |
| `system_b/test_app.py` | System B 单元测试（FastAPI + gRPC + ApiService） |
| `tests/test_integration.py` | A→B→C 完整链路联动测试 |
| `system_c/src/generated/mod.rs` | Rust 编译验证（cargo test） |

### 启动服务进行手动测试

```bash
# Terminal 1: 启动 System A
uv run --with flask python system_a/app.py

# Terminal 2: 启动 System B
uv run --with fastapi --with "uvicorn[standard]" --with grpcio --with grpcio-tools --with requests --with pydantic --with protobuf python system_b/app.py

# Terminal 3: 启动 System C
cd system_c && cargo run
```

### 手动验证

```bash
# 验证 System A
curl http://localhost:5001/api/data
curl http://localhost:5001/health

# 验证 System B (HTTP)
curl http://localhost:5002/api/data
curl http://localhost:5002/health
curl http://localhost:5002/status

# 验证 System C
# 查看终端输出，观察 gRPC 每 10 秒获取的数据
```
