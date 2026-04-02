"""Tests for System A - Flask JSON API"""
import pytest
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json == {"status": "healthy"}


def test_api_data(client):
    response = client.get("/api/data")
    assert response.status_code == 200
    data = response.json

    assert "items" in data
    assert "timestamp" in data
    assert len(data["items"]) == 3

    # Verify item structure
    item = data["items"][0]
    assert item["id"] == 1
    assert item["name"] == "item_one"
    assert item["value"] == 100
