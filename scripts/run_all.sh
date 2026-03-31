#!/bin/bash
set -e

cd /home/atituiset/Projects/rust-python-grpc-demo

echo "=== Starting System A (Flask JSON API) ==="
cd system_a
uv pip install -r requirements.txt --system 2>/dev/null || uv pip install -r requirements.txt 2>/dev/null || pip install -r requirements.txt 2>/dev/null || true
python app.py &
A_PID=$!
cd ..

sleep 2

echo ""
echo "=== Starting System B (FastAPI + gRPC) ==="
cd system_b
# Generate proto files if not exists
if [ ! -f generated/data_pb2.py ]; then
    uv run python -m grpc_tools.protoc -I../proto --python_out=generated --pyi_out=generated --grpc_python_out=generated ../proto/data.proto 2>/dev/null || \
    python -m grpc_tools.protoc -I../proto --python_out=generated --pyi_out=generated --grpc_python_out=generated ../proto/data.proto
fi
uv pip install -r requirements.txt --system 2>/dev/null || uv pip install -r requirements.txt 2>/dev/null || pip install -r requirements.txt 2>/dev/null || true
python app.py &
B_PID=$!
cd ..

sleep 2

echo ""
echo "=== Starting System C (Rust gRPC Client) ==="
cd system_c
cargo run &
C_PID=$!
cd ..

echo ""
echo "=== All systems started ==="
echo "System A (Flask):  http://localhost:5001"
echo "  - GET /api/data   - Returns JSON data"
echo "  - GET /health     - Health check"
echo ""
echo "System B (FastAPI): http://localhost:5002"
echo "  - GET /health     - Health check"
echo "  - GET /status     - Shows cached data from A"
echo "  - gRPC on :5002   - For System C"
echo ""
echo "System C (Rust):    Console output of fetched data"

echo ""
echo "Press Ctrl+C to stop all services"

cleanup() {
    echo ""
    echo "Stopping services..."
    kill $A_PID $B_PID $C_PID 2>/dev/null || true
    exit 0
}

trap cleanup SIGINT SIGTERM
wait
