"""
FastAPI backend for AI PM Resume Analyzer
Provides REST API for resume upload, analysis, and results retrieval
"""

import os
import sys
from pathlib import Path
from typing import Optional
import asyncio
import uuid
from datetime import datetime

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Query, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import aiofiles
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add parent directory to path to import analyzer
ROOT_DIR = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

# We'll use the analyze script directly via subprocess
ANALYZER_SCRIPT = ROOT_DIR / "bin" / "analyze"

# Initialize FastAPI app
app = FastAPI(
    title="AI PM Resume Analyzer",
    description="Web interface for analyzing AI PM resumes",
    version="2.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files and templates
FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(FRONTEND_DIR / "templates"))

# Create directories for uploads and outputs
UPLOAD_DIR = Path(__file__).parent.parent.parent / "uploads"
OUTPUT_DIR = Path(__file__).parent.parent.parent / "output"
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# In-memory storage for analysis jobs (in production, use Redis or database)
analysis_jobs = {}


class AnalysisStatus(BaseModel):
    """Status of an analysis job"""
    job_id: str
    status: str  # pending, processing, completed, failed
    progress: int  # 0-100
    message: str
    result: Optional[dict] = None
    error: Optional[str] = None


class SettingsUpdate(BaseModel):
    """API settings update"""
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    google_api_key: Optional[str] = None
    default_provider: Optional[str] = "openai"


@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Serve the main web interface"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.post("/api/upload")
async def upload_resume(file: UploadFile = File(...)):
    """
    Upload a resume file
    Returns: file_id for tracking
    """
    # Validate file type
    allowed_extensions = {".pdf", ".doc", ".docx", ".png", ".jpg", ".jpeg"}
    file_ext = Path(file.filename).suffix.lower()

    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
        )

    # Generate unique file ID
    file_id = str(uuid.uuid4())
    file_path = UPLOAD_DIR / f"{file_id}{file_ext}"

    # Save file
    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)

    return {
        "file_id": file_id,
        "filename": file.filename,
        "size": len(content),
        "path": str(file_path)
    }


async def run_analysis(job_id: str, file_path: str, provider: str, model: Optional[str], use_free_tier: bool = False):
    """
    Background task to run resume analysis
    """
    import subprocess
    import json

    try:
        # Update status
        analysis_jobs[job_id]["status"] = "processing"
        analysis_jobs[job_id]["progress"] = 10
        filename = analysis_jobs[job_id].get("filename", "resume")
        analysis_jobs[job_id]["message"] = f"Loading configuration for {filename}..."

        # Update progress
        analysis_jobs[job_id]["progress"] = 20
        analysis_jobs[job_id]["message"] = f"Extracting text from {filename}..."

        # Create job-specific output directory
        job_output_dir = OUTPUT_DIR / job_id
        job_output_dir.mkdir(parents=True, exist_ok=True)

        # Build command with job-specific output directory
        cmd = [str(ANALYZER_SCRIPT), file_path, "--provider", provider, "--output", str(job_output_dir)]

        # If using free tier, use OpenRouter
        if use_free_tier:
            cmd = [str(ANALYZER_SCRIPT), file_path, "--provider", "openai", "--output", str(job_output_dir)]
            # Get model from environment variable
            openrouter_model = os.getenv('OPENROUTER_MODEL', 'qwen/qwen-2.5-7b-instruct')
            cmd.extend(["--model", openrouter_model])
        elif model:
            cmd.extend(["--model", model])

        # Update progress
        analysis_jobs[job_id]["progress"] = 40
        tier_text = "Free Tier (OpenRouter)" if use_free_tier else provider.upper()
        analysis_jobs[job_id]["message"] = f"Analyzing {filename} with {tier_text}..."

        # Set environment variables
        env = os.environ.copy()
        if use_free_tier:
            # CRITICAL: Set OPENAI_API_KEY to OpenRouter key for free tier
            # This MUST override any existing OPENAI_API_KEY from .env
            env['OPENAI_API_KEY'] = os.getenv('OPENROUTER_API_KEY', '')
            print(f"🔧 Free tier: Setting OPENAI_API_KEY to OpenRouter key: {env['OPENAI_API_KEY'][:10]}...")
        else:
            # When using own key, don't interfere with environment
            pass

        # Run analysis using subprocess
        result_proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=str(ROOT_DIR),
            env=env
        )

        # Parse the JSON output from job-specific directory
        await asyncio.sleep(1)
        output_files = sorted(job_output_dir.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True)

        if not output_files:
            error_msg = result_proc.stderr if result_proc.stderr else result_proc.stdout
            raise Exception(f"No output files generated. Error: {error_msg}")

        json_path = output_files[0]
        with open(json_path, 'r') as f:
            result = json.load(f)

        # Update progress
        analysis_jobs[job_id]["progress"] = 80
        analysis_jobs[job_id]["message"] = f"Analysis complete for {filename}!"

        # Find the corresponding HTML and markdown files
        base_name = json_path.stem
        html_path = job_output_dir / f"{base_name}.html"
        md_path = job_output_dir / f"{base_name}.md"

        # Update status to completed
        analysis_jobs[job_id]["status"] = "completed"
        analysis_jobs[job_id]["progress"] = 100
        analysis_jobs[job_id]["message"] = f"Results ready for {filename}!"
        analysis_jobs[job_id]["result"] = {
            "analysis": result,
            "reports": {
                "markdown": str(md_path),
                "html": str(html_path),
                "json": str(json_path)
            }
        }

    except Exception as e:
        # Update status to failed
        analysis_jobs[job_id]["status"] = "failed"
        analysis_jobs[job_id]["error"] = str(e)
        analysis_jobs[job_id]["message"] = f"Analysis failed: {str(e)}"


@app.post("/api/analyze")
async def analyze_resume(
    background_tasks: BackgroundTasks,
    file_id: str = Query(...),
    provider: str = Query("openai"),
    model: Optional[str] = Query(None),
    use_free_tier: bool = Query(False)
):
    """
    Start resume analysis
    Returns: job_id for tracking progress
    """
    # Find the uploaded file
    file_path = None
    for ext in [".pdf", ".doc", ".docx", ".png", ".jpg", ".jpeg"]:
        potential_path = UPLOAD_DIR / f"{file_id}{ext}"
        if potential_path.exists():
            file_path = potential_path
            break

    if not file_path:
        raise HTTPException(status_code=404, detail="File not found")

    # Create job
    job_id = str(uuid.uuid4())
    analysis_jobs[job_id] = {
        "job_id": job_id,
        "file_id": file_id,
        "status": "pending",
        "progress": 0,
        "message": "Initializing...",
        "filename": file_path.name,
        "result": None,
        "error": None,
        "created_at": datetime.now().isoformat()
    }

    # Start background analysis
    background_tasks.add_task(run_analysis, job_id, str(file_path), provider, model, use_free_tier)

    return {"job_id": job_id}


@app.get("/api/status/{job_id}")
async def get_analysis_status(job_id: str):
    """
    Get status of an analysis job
    """
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    return analysis_jobs[job_id]


@app.get("/api/result/{job_id}")
async def get_analysis_result(job_id: str):
    """
    Get full analysis result
    """
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = analysis_jobs[job_id]

    if job["status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Analysis not completed. Status: {job['status']}"
        )

    return job["result"]


@app.get("/api/download/{job_id}/{format}")
async def download_report(job_id: str, format: str):
    """
    Download analysis report in specified format (html, markdown, json)
    """
    if job_id not in analysis_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = analysis_jobs[job_id]

    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Analysis not completed")

    # Get report path
    reports = job["result"]["reports"]

    if format not in reports:
        raise HTTPException(status_code=400, detail=f"Invalid format: {format}")

    file_path = Path(reports[format])

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Report file not found")

    return FileResponse(
        path=file_path,
        filename=file_path.name,
        media_type="application/octet-stream"
    )


@app.get("/api/settings")
async def get_settings():
    """Get current API settings (masked)"""
    # Read directly from .env file to get latest saved values
    env_path = Path(__file__).parent.parent.parent / '.env'
    env_content = {}
    if env_path.exists():
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_content[key.strip()] = value.strip()

    return {
        "openai_configured": bool(env_content.get('OPENAI_API_KEY')),
        "anthropic_configured": bool(env_content.get('ANTHROPIC_API_KEY')),
        "google_configured": bool(env_content.get('GOOGLE_API_KEY')),
        "default_provider": env_content.get('DEFAULT_PROVIDER', 'openai'),
        "free_tier_available": bool(os.getenv('OPENROUTER_API_KEY')),
        "available_providers": []
    }


@app.post("/api/settings")
async def update_settings(settings: SettingsUpdate):
    """Update API settings"""
    env_path = Path(__file__).parent.parent.parent / '.env'

    # Read existing .env
    env_content = {}
    if env_path.exists():
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_content[key.strip()] = value.strip()

    # Update with new values
    if settings.openai_api_key:
        env_content['OPENAI_API_KEY'] = settings.openai_api_key
    if settings.anthropic_api_key:
        env_content['ANTHROPIC_API_KEY'] = settings.anthropic_api_key
    if settings.google_api_key:
        env_content['GOOGLE_API_KEY'] = settings.google_api_key
    if settings.default_provider:
        env_content['DEFAULT_PROVIDER'] = settings.default_provider

    # Write back to .env
    with open(env_path, 'w') as f:
        f.write("# AI PM Resume Analyzer - API Keys Configuration\n\n")
        for key, value in env_content.items():
            f.write(f"{key}={value}\n")

    return {"message": "Settings updated successfully"}


@app.get("/api/providers")
async def get_available_providers():
    """Get list of available AI providers and models"""
    return {
        "providers": {
            "openai": {
                "name": "OpenAI",
                "models": ["gpt-5", "gpt-5-mini", "gpt-4o"],
                "default": "gpt-5"
            },
            "anthropic": {
                "name": "Anthropic",
                "models": ["claude-sonnet-4-5-20250929", "claude-haiku-4-5", "claude-opus-4-1"],
                "default": "claude-sonnet-4-5-20250929"
            },
            "google": {
                "name": "Google",
                "models": ["gemini-2.5-pro", "gemini-2.5-flash"],
                "default": "gemini-2.5-pro"
            }
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
