#!/bin/bash
set -e

cd /home/atituiset/Projects/rust-python-grpc-demo

echo "Generating Python gRPC code for System B..."
cd system_b
python -m grpc_tools.protoc -I../proto --python_out=generated --pyi_out=generated --grpc_python_out=generated ../proto/data.proto
touch generated/__init__.py
touch generated/py.typed
echo "Python proto files generated."

echo ""
echo "Proto files location:"
echo "  - proto/data.proto"
echo "  - system_b/generated/data_pb2.py"
echo "  - system_b/generated/data_pb2_grpc.py"
