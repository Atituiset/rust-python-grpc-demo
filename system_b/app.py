import asyncio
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

app = FastAPI()

# Global cache for data from System A
cached_data: Optional[dict] = None
cache_lock = threading.Lock()

SYSTEM_A_URL = "http://localhost:5001/api/data"

class DataItem(BaseModel):
    id: int
    name: str
    value: int

class DataResponse(BaseModel):
    items: list[DataItem]
    timestamp: str

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/status")
def status():
    with cache_lock:
        return {
            "system_a_url": SYSTEM_A_URL,
            "cached_data": cached_data,
            "cache_timestamp": cached_data.get("timestamp") if cached_data else None
        }

def fetch_data_from_a():
    """Fetch data from System A"""
    try:
        response = requests.get(SYSTEM_A_URL, timeout=5)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error fetching from System A: {e}")
        return None

def refresh_cache():
    """Background task to refresh cache from System A"""
    global cached_data
    while True:
        data = fetch_data_from_a()
        if data:
            with cache_lock:
                cached_data = data
            print(f"Cache refreshed at {datetime.utcnow().isoformat()}")
        time.sleep(30)

# gRPC Service Implementation
class DataServiceServicer(data_pb2_grpc.DataServiceServicer):
    def GetData(self, request, context):
        with cache_lock:
            if cached_data is None:
                context.set_code(grpc.StatusCode.UNAVAILABLE)
                context.set_details("Data not available from System A")
                return data_pb2.DataResponse()

            items = []
            for item in cached_data.get("items", []):
                items.append(data_pb2.DataItem(
                    id=item["id"],
                    name=item["name"],
                    value=item["value"]
                ))

            return data_pb2.DataResponse(
                items=items,
                timestamp=cached_data.get("timestamp", "")
            )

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
    data = fetch_data_from_a()
    if data:
        with cache_lock:
            cached_data = data

    # Start background refresh thread
    refresh_thread = threading.Thread(target=refresh_cache, daemon=True)
    refresh_thread.start()

    # Start gRPC server in background
    grpc_thread = threading.Thread(target=serve_grpc, daemon=True)
    grpc_thread.start()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5002)
