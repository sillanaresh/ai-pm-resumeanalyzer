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

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Query
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import aiofiles

# Add parent directory to path to import analyzer
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# Import the existing analyzer
from bin.analyze import ResumeAnalyzer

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
async def root():
    """Serve the main web interface"""
    from fastapi import Request
    return templates.TemplateResponse("index.html", {"request": Request})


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


async def run_analysis(job_id: str, file_path: str, provider: str, model: Optional[str]):
    """
    Background task to run resume analysis
    """
    try:
        # Update status
        analysis_jobs[job_id]["status"] = "processing"
        analysis_jobs[job_id]["progress"] = 10
        analysis_jobs[job_id]["message"] = "Loading configuration..."

        # Load environment variables
        from dotenv import load_dotenv
        load_dotenv()

        # Get API key
        api_key = os.getenv(f'{provider.upper()}_API_KEY')
        if not api_key:
            raise ValueError(f"No API key found for provider: {provider}")

        # Update progress
        analysis_jobs[job_id]["progress"] = 20
        analysis_jobs[job_id]["message"] = "Extracting resume text..."

        # Initialize analyzer
        analyzer = ResumeAnalyzer(api_provider=provider, api_key=api_key, model=model)

        # Update progress
        analysis_jobs[job_id]["progress"] = 40
        analysis_jobs[job_id]["message"] = f"Analyzing with {provider.upper()}..."

        # Run analysis
        result = analyzer.analyze_resume(file_path, enable_vision=False)

        # Update progress
        analysis_jobs[job_id]["progress"] = 80
        analysis_jobs[job_id]["message"] = "Generating reports..."

        # Generate reports
        from templates.output_generator import generate_markdown, generate_html

        candidate_name = result.get('candidate_name', 'Candidate').replace(' ', '_')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        base_filename = f"{candidate_name}_{timestamp}"

        # Generate markdown
        md_path = OUTPUT_DIR / f"{base_filename}.md"
        generate_markdown(result, md_path)

        # Generate HTML
        html_path = OUTPUT_DIR / f"{base_filename}.html"
        generate_html(result, html_path)

        # Save JSON
        import json
        json_path = OUTPUT_DIR / f"{base_filename}.json"
        with open(json_path, 'w') as f:
            json.dump(result, f, indent=2)

        # Update status to completed
        analysis_jobs[job_id]["status"] = "completed"
        analysis_jobs[job_id]["progress"] = 100
        analysis_jobs[job_id]["message"] = "Analysis complete!"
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
    model: Optional[str] = Query(None)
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
        "message": "Queued for analysis...",
        "result": None,
        "error": None,
        "created_at": datetime.now().isoformat()
    }

    # Start background analysis
    background_tasks.add_task(run_analysis, job_id, str(file_path), provider, model)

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
    from dotenv import load_dotenv
    load_dotenv()

    return {
        "openai_configured": bool(os.getenv('OPENAI_API_KEY')),
        "anthropic_configured": bool(os.getenv('ANTHROPIC_API_KEY')),
        "google_configured": bool(os.getenv('GOOGLE_API_KEY')),
        "default_provider": os.getenv('DEFAULT_PROVIDER', 'openai'),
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
                "models": list(ResumeAnalyzer.AVAILABLE_MODELS["openai"].keys()),
                "default": ResumeAnalyzer.DEFAULT_MODELS["openai"]
            },
            "anthropic": {
                "name": "Anthropic",
                "models": list(ResumeAnalyzer.AVAILABLE_MODELS["anthropic"].keys()),
                "default": ResumeAnalyzer.DEFAULT_MODELS["anthropic"]
            },
            "google": {
                "name": "Google",
                "models": list(ResumeAnalyzer.AVAILABLE_MODELS["google"].keys()),
                "default": ResumeAnalyzer.DEFAULT_MODELS["google"]
            }
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
