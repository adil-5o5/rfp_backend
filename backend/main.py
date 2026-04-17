import os
import sys
from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException, Depends, Security
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader
from pydantic import BaseModel
from utils.logger import get_logger

from agents.orchestrator import OrchestratorAgent

logger = get_logger()
API_KEY_NAME = "X-Vortex-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

def get_api_key(api_key: str = Security(api_key_header)):
    expected_api_key = os.getenv("API_KEY", "vortex_secret_key_123")
    if api_key == expected_api_key:
        return api_key
    raise HTTPException(status_code=403, detail="Could not validate credentials")

# Pydantic Models
class UploadResponse(BaseModel):
    filename: str

class GenerateRequest(BaseModel):
    filename: str

class GenerateResponse(BaseModel):
    message: str
    output_file: str

class StatusResponse(BaseModel):
    ready: bool

class AnalyticsResponse(BaseModel):
    total_proposals: int
    active_count: int
    completed_count: int
    avg_compliance: float
    cost_distribution: dict # {baseline: X, competitive: Y, premium: Z}

app = FastAPI()

# Allow CORS for local dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
OUTPUT_DIR = "outputs"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Initialize Orchestrator globally to load models once at startup
orch_instance = OrchestratorAgent()

@app.post("/upload", response_model=UploadResponse)
async def upload_rfp(file: UploadFile = File(...), api_key: str = Depends(get_api_key)):
    logger.info(f"Uploading file: {file.filename}")
    if not file.filename.lower().endswith(".pdf"):
        logger.warning(f"Unsupported file type: {file.filename}")
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as f:
        f.write(await file.read())
    return {"filename": file.filename}

@app.get("/extract/{filename}")
async def extract_requirements(filename: str, api_key: str = Depends(get_api_key)):
    """Exposes the initial extraction for manual review."""
    pdf_path = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(pdf_path):
        raise HTTPException(status_code=404, detail="File not found.")
    try:
        data = orch_instance.extract_only(pdf_path)
        return data
    except Exception as e:
        logger.error(f"Extraction failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/generate", response_model=GenerateResponse)
async def generate_proposal(request: dict, background_tasks: BackgroundTasks, api_key: str = Depends(get_api_key)):
    filename = request.get("filename")
    persona = request.get("persona", "Executive")
    logger.info(f"Generating proposal for: {filename} with persona: {persona}")
    pdf_path = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(pdf_path):
        logger.error(f"File not found: {pdf_path}")
        raise HTTPException(status_code=404, detail="File not found.")
    output_file = os.path.join(OUTPUT_DIR, f"proposal_{filename}")
    def run_orchestrator():
        try:
            orch_instance.run_and_export(pdf_path, output_file, persona=persona)
            logger.info(f"Successfully exported proposal: {output_file}")
        except Exception as e:
            logger.exception(f"Error during orchestrator run: {str(e)}")
    
    background_tasks.add_task(run_orchestrator)
    return {"message": "Proposal generation started.", "output_file": f"proposal_{filename}"}

@app.post("/generate_final")
async def generate_final_proposal(request: dict, background_tasks: BackgroundTasks, api_key: str = Depends(get_api_key)):
    """Generates the final proposal using potentially modified requirements from the user."""
    filename = request.get("filename")
    user_feedback = request.get("feedback")
    persona = request.get("persona", "Executive")
    
    output_file = os.path.join(OUTPUT_DIR, f"proposal_{filename}")
    pdf_path = os.path.join(UPLOAD_DIR, filename)
    
    def run_orchestrator():
        try:
            # Pass user feedback directly to the orchestrator
            orch_instance.run_and_export(pdf_path, output_file, user_feedback=user_feedback, persona=persona)
            logger.info(f"Successfully exported final proposal with feedback and persona {persona}: {output_file}")
        except Exception as e:
            logger.exception(f"Error during final orchestrator run: {str(e)}")

    background_tasks.add_task(run_orchestrator)
    return {"message": "Final generation started.", "output_file": f"proposal_{filename}"}

@app.get("/download/{output_file}")
async def download_proposal(output_file: str):
    file_path = os.path.join(OUTPUT_DIR, output_file)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Proposal not ready yet.")
    return FileResponse(file_path, media_type="application/pdf", filename=output_file)

@app.get("/status/{output_file}")
def check_status(output_file: str):
    file_path = os.path.join(OUTPUT_DIR, output_file)
    return {"ready": os.path.exists(file_path)}

@app.get("/metadata/{output_file}")
def get_metadata(output_file: str):
    meta_file = os.path.join(OUTPUT_DIR, output_file.replace('.pdf', '.json'))
    if not os.path.exists(meta_file):
        raise HTTPException(status_code=404, detail="Metadata not found")
    with open(meta_file, 'r') as f:
        import json
        return json.load(f)

@app.get("/analytics")
def get_analytics(api_key: str = Depends(get_api_key)):
    """Aggregates analytics from generated proposals."""
    proposals = [f for f in os.listdir(OUTPUT_DIR) if f.startswith("proposal_")]
    completed = len(proposals)
    uploads = [f for f in os.listdir(UPLOAD_DIR)]
    active = max(0, len(uploads) - completed)
    
    # Mock some data for the charts since we don't have a DB yet
    # In a real app, we'd parse the generated proposal files or read from a DB
    return {
        "total_proposals": len(uploads),
        "active_count": active,
        "completed_count": completed,
        "avg_compliance": 85.5 if completed > 0 else 0.0,
        "cost_distribution": {
            "baseline": 12000 * completed,
            "competitive": 18000 * completed,
            "premium": 25000 * completed
        }
    }


@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/compare")
async def compare_proposals_endpoint(request: dict, api_key: str = Depends(get_api_key)):
    """Compares two proposals and returns the delta."""
    file_a = request.get("file_a")
    file_b = request.get("file_b")
    # For demo purposes, we return a mock comparison
    return {
        "requirement_diffs": [
            {"id": "REQ-001", "proposal_a": "System must support 500 concurrent users.", "proposal_b": "System must support 5,000 concurrent users.", "status": "modified"},
            {"id": "REQ-002", "proposal_a": "OIDC Authentication required.", "proposal_b": "OIDC and SAML 2.0 Authentication required.", "status": "modified"},
            {"id": "REQ-005", "proposal_a": None, "proposal_b": "Multi-region failover (99.99% uptime).", "status": "added"},
        ],
        "pricing_delta": {
            "total_a": 45000,
            "total_b": 125000,
            "currency": "USD"
        }
    }

@app.get("/history")
async def get_history_endpoint(api_key: str = Depends(get_api_key)):
    """Returns a mock history for the VORTEX demo."""
    return [
        {"id": "1", "filename": "Cloud_System_v1.pdf", "output_file": "proposal_RFP_Cloud_Services.pdf", "status": "completed", "createdAt": "2024-03-20T10:00:00Z"},
        {"id": "2", "filename": "Security_Protocols.pdf", "output_file": "proposal_RFP_Security_Audit.pdf", "status": "completed", "createdAt": "2024-03-21T14:30:00Z"},
    ]
