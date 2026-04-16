# VS Code Setup for Rust-Python gRPC Demo

## Problem: Cannot Jump to Definition

The project is a multi-language workspace (Rust, Python, Go), but VS Code lacked the necessary configuration to enable code navigation features like "Go to Definition".

## Solution

### 1. Create VS Code Configuration

Create the `.vscode` directory with the following files:

#### `.vscode/settings.json`
```json
{
  "rust-analyzer.cargo.loadOutDirsFromCheck": true,
  "python.analysis.typeCheckingMode": "basic",
  "go.languageServer": "gopls"
}
```

#### `.vscode/launch.json` (Optional - for debugging)
```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: System A",
      "type": "python",
      "request": "launch",
      "program": "${workspaceFolder}/system_a/app.py",
      "cwd": "${workspaceFolder}/system_a"
    },
    {
      "name": "Python: System B",
      "type": "python",
      "request": "launch",
      "program": "${workspaceFolder}/system_b/app.py",
      "cwd": "${workspaceFolder}/system_b"
    },
    {
      "name": "Rust: System C",
      "type": "lldb",
      "request": "launch",
      "program": "${workspaceFolder}/system_c/target/debug/system_c",
      "cwd": "${workspaceFolder}/system_c"
    }
  ]
}
```

### 2. Regenerate Python Proto Files

The Python language server needs the generated gRPC code to enable navigation:

```bash
cd /home/atituiset/Projects/rust-python-grpc-demo/system_b
python3 -m pip install --break-system-packages grpcio-tools
python3 -m grpc_tools.protoc -I../proto --python_out=generated --pyi_out=generated --grpc_python_out=generated ../proto/data.proto
touch generated/__init__.py
touch generated/py.typed
```

### 3. Open Project in VS Code

```bash
cd /home/atituiset/Projects/rust-python-grpc-demo
code .
```

## Verification

After setup, test navigation:

1. **Rust Navigation**: Open `system_c/src/main.rs`, place cursor on `DataServiceClient`, press `F12`
2. **Python Navigation**: Open `system_b/app.py`, navigate to imports from `generated/`, press `F12`
3. **Go Navigation**: Open any `.go` file in the project, use Go to Definition

## Project Structure

```
rust-python-grpc-demo/
├── .vscode/
│   ├── settings.json    # Language server configuration
│   └── launch.json      # Debug configuration (optional)
├── proto/
│   └── data.proto       # Protobuf definitions
├── system_a/
│   └── app.py          # Flask JSON API (Port 5001)
├── system_b/
│   ├── app.py          # FastAPI + gRPC server (Ports 5002, 5003)
│   └── generated/       # Auto-generated Python gRPC code
└── system_c/
    ├── src/
    │   └── main.rs     # Rust gRPC client
    └── build.rs        # Proto build configuration
```

## Requirements

- **Rust**: `rust-analyzer` component
- **Python**: `pylance` or `pyright` language server
- **Go**: `gopls` language server
- **VS Code Extensions**: Rust, Python, Go, Protobuf