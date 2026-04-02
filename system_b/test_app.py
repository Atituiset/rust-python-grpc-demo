"""Tests for System B - FastAPI + gRPC"""
import pytest
from unittest.mock import patch, MagicMock
from app import app, api_service


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    return TestClient(app)


@pytest.fixture
def mock_cache():
    """Mock cached data from System A"""
    return {
        "items": [
            {"id": 1, "name": "test_item", "value": 42}
        ],
        "timestamp": "2026-04-02T12:00:00Z"
    }


class TestHealth:
    def test_health(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}


class TestApiEndpoints:
    @patch.object(api_service, "get_data")
    def test_get_data(self, mock_get_data, client, mock_cache):
        from app import DataResponse
        mock_get_data.return_value = DataResponse(
            items=[{"id": 1, "name": "test_item", "value": 42}],
            timestamp="2026-04-02T12:00:00Z"
        )

        response = client.get("/api/data")
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["name"] == "test_item"

    @patch.object(api_service, "get_status")
    def test_status(self, mock_status, client):
        mock_status.return_value = {
            "system_a_url": "http://localhost:5001/api/data",
            "cached_data": {"items": [], "timestamp": "2026-04-02T12:00:00Z"},
            "cache_timestamp": "2026-04-02T12:00:00Z"
        }

        response = client.get("/status")
        assert response.status_code == 200
        data = response.json()
        assert "system_a_url" in data
        assert "cached_data" in data


class TestApiService:
    def test_get_data_no_cache(self):
        """Test get_data raises when cache is empty"""
        api_service._cache = None
        with pytest.raises(ValueError, match="Data not available"):
            api_service.get_data()

    def test_get_data_with_cache(self, mock_cache):
        """Test get_data returns cached data"""
        api_service._cache = mock_cache
        result = api_service.get_data()
        assert len(result.items) == 1
        assert result.items[0].name == "test_item"

    def test_fetch_data_from_a_success(self):
        """Test successful fetch from System A"""
        with patch("app.requests.get") as mock_get:
            mock_response = MagicMock()
            mock_response.json.return_value = mock_cache
            mock_response.raise_for_status = MagicMock()
            mock_get.return_value = mock_response

            result = api_service.fetch_data_from_a()
            assert result == mock_cache

    def test_fetch_data_from_a_failure(self):
        """Test fetch failure returns None"""
        with patch("app.requests.get") as mock_get:
            mock_get.side_effect = Exception("Connection error")
            result = api_service.fetch_data_from_a()
            assert result is None


class TestGrpcServicer:
    def test_grpc_get_data_success(self, mock_cache):
        """Test gRPC GetData returns cached data"""
        from unittest.mock import MagicMock
        from app import DataServiceServicer
        import data_pb2

        api_service._cache = mock_cache

        servicer = DataServiceServicer()
        request = MagicMock()
        context = MagicMock()

        response = servicer.GetData(request, context)

        assert isinstance(response, data_pb2.DataResponse)
        assert len(response.items) == 1
        assert response.items[0].name == "test_item"

    def test_grpc_get_data_unavailable(self):
        """Test gRPC returns UNAVAILABLE when cache is empty"""
        from unittest.mock import MagicMock
        from app import DataServiceServicer
        import grpc
        import data_pb2

        api_service._cache = None

        servicer = DataServiceServicer()
        request = MagicMock()
        context = MagicMock()

        response = servicer.GetData(request, context)

        context.set_code.assert_called_with(grpc.StatusCode.UNAVAILABLE)
        assert isinstance(response, data_pb2.DataResponse)
