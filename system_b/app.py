"""
System B: Unified FastAPI + gRPC server
Both interfaces share the same API service layer.
"""
import threading
import time
from concurrent import futures
from datetime import datetime
from typing import Optional

import grpc
import requests
from fastapi import FastAPI
from pydantic import BaseModel

import sys
import os

# Add generated directory to path (relative to this script's location)
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_script_dir, 'generated'))

import data_pb2
import data_pb2_grpc

# =============================================================================
# Shared API Models & Service
# =============================================================================

SYSTEM_A_URL = "http://localhost:5001/api/data"

class DataItem(BaseModel):
    id: int
    name: str
    value: int

class DataResponse(BaseModel):
    items: list[DataItem]
    timestamp: str

class ApiService:
    """Shared API service - used by both FastAPI and gRPC"""

    def __init__(self):
        self._cache: Optional[dict] = None
        self._cache_lock = threading.Lock()

    def fetch_data_from_a(self) -> Optional[dict]:
        """Fetch data from System A"""
        try:
            response = requests.get(SYSTEM_A_URL, timeout=5)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching from System A: {e}")
            return None

    def refresh_cache(self):
        """Background task to refresh cache from System A"""
        while True:
            data = self.fetch_data_from_a()
            if data:
                with self._cache_lock:
                    self._cache = data
                print(f"Cache refreshed at {datetime.utcnow().isoformat()}")
            time.sleep(30)

    def get_data(self) -> DataResponse:
        """Get data - shared by both FastAPI and gRPC"""
        with self._cache_lock:
            if self._cache is None:
                raise ValueError("Data not available from System A")

            items = [DataItem(**item) for item in self._cache.get("items", [])]
            return DataResponse(
                items=items,
                timestamp=self._cache.get("timestamp", "")
            )

    def get_status(self) -> dict:
        """Get service status"""
        with self._cache_lock:
            return {
                "system_a_url": SYSTEM_A_URL,
                "cached_data": self._cache,
                "cache_timestamp": self._cache.get("timestamp") if self._cache else None
            }

# Global service instance
api_service = ApiService()

# =============================================================================
# FastAPI App
# =============================================================================

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/api/data", response_model=DataResponse)
def get_data():
    """FastAPI endpoint - uses shared ApiService"""
    return api_service.get_data()

@app.get("/status")
def status():
    return api_service.get_status()

# =============================================================================
# gRPC Service Implementation
# =============================================================================

class DataServiceServicer(data_pb2_grpc.DataServiceServicer):
    """gRPC servicer - delegates to shared ApiService"""

    def GetData(self, request, context):
        try:
            response = api_service.get_data()
            items = [
                data_pb2.DataItem(id=item.id, name=item.name, value=item.value)
                for item in response.items
            ]
            return data_pb2.DataResponse(items=items, timestamp=response.timestamp)
        except ValueError as e:
            context.set_code(grpc.StatusCode.UNAVAILABLE)
            context.set_details(str(e))
            return data_pb2.DataResponse()

def serve_grpc():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    data_pb2_grpc.add_DataServiceServicer_to_server(DataServiceServicer(), server)
    server.add_insecure_port('[::]:5003')
    server.start()
    print("gRPC server started on port 5003")
    server.wait_for_termination()

@app.on_event("startup")
def startup_event():
    # Initial fetch
    data = api_service.fetch_data_from_a()
    if data:
        with api_service._cache_lock:
            api_service._cache = data

    # Start background refresh thread
    refresh_thread = threading.Thread(target=api_service.refresh_cache, daemon=True)
    refresh_thread.start()

    # Start gRPC server in background
    grpc_thread = threading.Thread(target=serve_grpc, daemon=True)
    grpc_thread.start()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5002)
