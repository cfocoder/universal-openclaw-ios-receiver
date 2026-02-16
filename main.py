import os
import httpx
import logging
import uuid
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Dict, Optional
from fastapi import FastAPI, HTTPException, Header, Depends, BackgroundTasks, Request
from pydantic import BaseModel
from dotenv import load_dotenv

# 1. Configuration & Environment
load_dotenv()
VERSION = "0.1.1"

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("universal-bridge")

# Fail fast if API Key is missing
API_KEY = os.getenv("BRIDGE_API_KEY")
if not API_KEY:
    logger.error("BRIDGE_API_KEY is not set! The service will not start.")
    raise RuntimeError("BRIDGE_API_KEY environment variable is required.")

N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL")
OPENCLAW_API_URL = os.getenv("OPENCLAW_API_URL")
MAX_PAYLOAD_SIZE = 10 * 1024 * 1024  # 10MB limit

# 2. Lifecycle & Shared Resources
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Setup: Create a shared httpx client
    app.state.http_client = httpx.AsyncClient(timeout=10.0)
    yield
    # Teardown: Close the client
    await app.state.http_client.aclose()

# 3. App Definition
app = FastAPI(
    title="Universal OpenClaw iOS Receiver",
    description="Universal bridge to send data from iPhone to OpenClaw or n8n.",
    version=VERSION,
    lifespan=lifespan
)

# 4. Middleware
@app.middleware("http")
async def limit_payload_size(request: Request, call_next):
    if request.method == "POST":
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > MAX_PAYLOAD_SIZE:
            raise HTTPException(status_code=413, detail="Payload too large")
    return await call_next(request)

# 5. Dependencies & Models
def verify_api_key(x_api_key: str = Header(None, alias="X-API-Key")):
    if not x_api_key or x_api_key != API_KEY:
        logger.warning("Unauthorized access attempt: Invalid or missing API Key.")
        raise HTTPException(status_code=403, detail="Unauthorized")
    return x_api_key

class DataPayload(BaseModel):
    type: str
    source: str = "iPhone"
    data: Dict[str, Any]
    timestamp: Optional[str] = None

# 6. Helper Functions
async def forward_with_retry(url: str, payload: dict, service_name: str, max_retries: int = 3):
    """
    Forward payload to a service with basic retry logic and exponential backoff.
    """
    client = app.state.http_client
    for attempt in range(max_retries):
        try:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            logger.info(f"Successfully forwarded to {service_name} (Attempt {attempt + 1})")
            return
        except Exception as e:
            wait_time = 2 ** attempt  # Exponential: 1s, 2s, 4s...
            logger.error(f"Attempt {attempt + 1} failed for {service_name}: {e}. Retrying in {wait_time}s...")
            if attempt < max_retries - 1:
                await asyncio.sleep(wait_time)
            else:
                logger.error(f"All {max_retries} attempts failed for {service_name}.")

async def background_forwarder(payload: DataPayload, event_id: str):
    payload_dict = payload.model_dump()
    payload_dict["event_id"] = event_id

    tasks = []
    if N8N_WEBHOOK_URL:
        tasks.append(forward_with_retry(N8N_WEBHOOK_URL, payload_dict, "n8n"))
    if OPENCLAW_API_URL:
        tasks.append(forward_with_retry(OPENCLAW_API_URL, payload_dict, "OpenClaw"))
    
    if tasks:
        await asyncio.gather(*tasks)

# 7. Endpoints
@app.get("/")
@app.get("/health")
async def health_check():
    return {
        "status": "healthy", 
        "service": "Universal OpenClaw iOS Receiver",
        "version": VERSION,
        "timestamp": datetime.now().isoformat()
    }

@app.post("/ingest", dependencies=[Depends(verify_api_key)])
async def ingest_data(payload: DataPayload, background_tasks: BackgroundTasks):
    event_id = str(uuid.uuid4())
    logger.info(f"Event received: {payload.type} | ID: {event_id}")
    
    if not payload.timestamp:
        payload.timestamp = datetime.now().isoformat()

    background_tasks.add_task(background_forwarder, payload, event_id)

    return {
        "status": "success",
        "message": f"Event '{payload.type}' ingested",
        "id": event_id
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
