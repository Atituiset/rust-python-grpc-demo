"""
Integration tests for the full A → B → C pipeline.
Requires all three services to be running.
"""
import pytest
import requests
import os
import sys

# Add system_b generated to path for gRPC
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
generated_path = os.path.join(project_root, 'system_b', 'generated')
sys.path.insert(0, generated_path)

import grpc
import data_pb2
import data_pb2_grpc


class TestSystemA:
    """Tests for System A - Flask JSON API"""

    def test_health(self):
        response = requests.get("http://localhost:5001/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}

    def test_api_data_returns_valid_structure(self):
        response = requests.get("http://localhost:5001/api/data")
        assert response.status_code == 200
        data = response.json()

        assert "items" in data
        assert "timestamp" in data
        assert isinstance(data["items"], list)
        assert len(data["items"]) > 0


class TestSystemB:
    """Tests for System B - FastAPI + gRPC"""

    def test_health(self):
        response = requests.get("http://localhost:5002/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}

    def test_http_endpoint_returns_data(self):
        """Test that FastAPI HTTP endpoint returns data from cache"""
        response = requests.get("http://localhost:5002/api/data")
        assert response.status_code == 200
        data = response.json()

        assert "items" in data
        assert "timestamp" in data
        # Should have data from System A
        assert len(data["items"]) == 3

    def test_status_shows_cache(self):
        """Test that status endpoint shows cache info"""
        response = requests.get("http://localhost:5002/status")
        assert response.status_code == 200
        data = response.json()

        assert "system_a_url" in data
        assert "cached_data" in data
        assert data["cached_data"] is not None


class TestGrpcConnection:
    """Tests for gRPC connection between B and C"""

    def test_grpc_channel_can_connect(self):
        """Test that gRPC channel can be established"""
        channel = grpc.insecure_channel('[::1]:5003')
        try:
            grpc.channel_ready_future(channel).result(timeout=10)
        except Exception as e:
            pytest.fail(f"Failed to connect to gRPC server: {e}")
        finally:
            channel.close()

    def test_grpc_get_data_returns_valid_response(self):
        """Test that gRPC GetData returns valid protobuf response"""
        channel = grpc.insecure_channel('[::1]:5003')
        try:
            stub = data_pb2_grpc.DataServiceStub(channel)

            # Call GetData with Empty message
            response = stub.GetData(data_pb2.Empty(), timeout=10)

            assert isinstance(response, data_pb2.DataResponse)
            assert len(response.items) == 3
            assert response.timestamp != ""

            # Verify item structure
            item = response.items[0]
            assert item.id == 1
            assert item.name == "item_one"
            assert item.value == 100
        finally:
            channel.close()


class TestFullPipeline:
    """End-to-end tests for the complete A → B → C pipeline"""

    def test_data_flow_a_to_b_via_http(self):
        """Test data flows from A to B via HTTP"""
        # Get data from A
        resp_a = requests.get("http://localhost:5001/api/data")
        data_a = resp_a.json()

        # Get data from B
        resp_b = requests.get("http://localhost:5002/api/data")
        data_b = resp_b.json()

        # B should have received data from A
        assert len(data_b["items"]) == len(data_a["items"])
        assert data_b["items"][0]["id"] == data_a["items"][0]["id"]

    def test_data_flow_b_to_c_via_grpc(self):
        """Test data flows from B to C via gRPC"""
        channel = grpc.insecure_channel('[::1]:5003')
        try:
            stub = data_pb2_grpc.DataServiceStub(channel)
            response = stub.GetData(data_pb2.Empty(), timeout=10)

            # Verify gRPC response has data
            assert len(response.items) == 3
            assert response.items[0].name == "item_one"
            assert response.items[0].value == 100
        finally:
            channel.close()

    def test_timestamp_consistency(self):
        """Test that both A and B have valid timestamps"""
        resp_a = requests.get("http://localhost:5001/api/data")
        data_a = resp_a.json()
        timestamp_a = data_a["timestamp"]

        resp_b = requests.get("http://localhost:5002/api/data")
        data_b = resp_b.json()
        timestamp_b = data_b["timestamp"]

        # Both should have valid ISO timestamps
        assert timestamp_a.endswith('Z')
        assert timestamp_b.endswith('Z')
        # Both should be from the same era (2026)
        assert "2026" in timestamp_a
        assert "2026" in timestamp_b
