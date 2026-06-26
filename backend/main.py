import uuid
import logging
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).parent / ".env")

from fastapi import FastAPI, File, UploadFile, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel

from backend import config
from backend import storage
from backend import hayabusa_runner
from backend import llm_agent
from backend.models import (
    AnalyzeRequest,
    HayabusaParams,
    JobResponse,
    JobStatus,
    HayabusaCommand,
)

LOG_FILE = Path(__file__).parent.parent / "logs" / "agent.log"
LOG_FILE.parent.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Hayabusa Dashboard API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

config.JOBS_DIR.mkdir(parents=True, exist_ok=True)


# ── helpers ──────────────────────────────────────────────────────────────────

def _validate_evtx(filename: str, size: int) -> None:
    if not filename.lower().endswith(".evtx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only .evtx files are accepted. Got: {filename}",
        )
    if size > config.MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File {filename} exceeds the {config.MAX_UPLOAD_BYTES // (1024*1024)} MB limit.",
        )


def _job_must_exist(job_id: str) -> None:
    if not storage.job_dir(job_id).exists():
        raise HTTPException(status_code=404, detail="Job not found")


# ── routes ───────────────────────────────────────────────────────────────────

@app.post("/api/jobs", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(files: list[UploadFile] = File(...)):
    """Upload one or more .evtx files and create a scan job."""
    if not files:
        raise HTTPException(status_code=400, detail="At least one file is required.")

    job_id = str(uuid.uuid4())
    storage.create_job_dirs(job_id)

    for upload in files:
        data = await upload.read()
        _validate_evtx(upload.filename, len(data))
        # Sanitize filename — strip any path components
        safe_name = Path(upload.filename).name
        storage.save_upload(job_id, safe_name, data)

    logger.info("Job %s created with %d file(s)", job_id, len(files))

    return JobResponse(
        job_id=job_id,
        status=JobStatus.pending,
        message=f"{len(files)} file(s) uploaded. POST /api/jobs/{job_id}/analyze to start scan.",
    )


@app.post("/api/jobs/{job_id}/analyze", response_model=JobResponse)
async def analyze_job(job_id: str, body: AnalyzeRequest = AnalyzeRequest()):
    """
    Run a Hayabusa scan on the uploaded files.
    Phase 2: uses default params (or params supplied directly).
    Phase 4: 'prompt' field will be sent to the LLM agent first.
    """
    _job_must_exist(job_id)

    evtx_files = storage.list_evtx_files(job_id)
    if not evtx_files:
        raise HTTPException(status_code=400, detail="No .evtx files found for this job.")

    # Phase 4: if a prompt is provided, send it to the LLM agent.
    if body.prompt:
        logger.info("Job %s — prompt received: %s", job_id, body.prompt)
        params = llm_agent.prompt_to_params(body.prompt)
        logger.info("Job %s — LLM resolved to: %s", job_id, params)
    else:
        params = body.params or HayabusaParams()

    logger.info("Job %s starting scan with command=%s", job_id, params.command)

    result = hayabusa_runner.run(job_id, params)

    if not result.success:
        return JobResponse(
            job_id=job_id,
            status=JobStatus.failed,
            error=result.stderr or "Hayabusa returned a non-zero exit code.",
        )

    return JobResponse(
        job_id=job_id,
        status=JobStatus.done,
        message="Scan complete.",
        download_url=f"/api/jobs/{job_id}/download",
        report_url=f"/api/jobs/{job_id}/report" if storage.report_exists(job_id) else None,
    )


@app.get("/api/jobs/{job_id}", response_model=JobResponse)
async def get_job(job_id: str):
    """
    Poll job status.
    Phase 2: sync — will always be done or failed after analyze completes.
    Phase 5: async — may return 'running' while scan is in progress.
    """
    _job_must_exist(job_id)

    if storage.csv_exists(job_id):
        return JobResponse(
            job_id=job_id,
            status=JobStatus.done,
            download_url=f"/api/jobs/{job_id}/download",
        )

    return JobResponse(job_id=job_id, status=JobStatus.pending)


@app.get("/api/jobs/{job_id}/download")
async def download_csv(job_id: str):
    """Return the timeline CSV file."""
    _job_must_exist(job_id)

    if not storage.csv_exists(job_id):
        raise HTTPException(status_code=404, detail="CSV not ready. Run analyze first.")

    csv_bytes = storage.read_csv_bytes(job_id)

    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="timeline-{job_id}.csv"'},
    )


class DirectoryRequest(BaseModel):
    directory_path: str


@app.post("/api/jobs/from-directory", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job_from_directory(body: DirectoryRequest):
    """
    Create a job by pointing at a server-side directory of .evtx files.
    Useful when files are already on the machine (e.g. Docker volume mount).
    """
    src = Path(body.directory_path).resolve()

    if not src.exists() or not src.is_dir():
        raise HTTPException(status_code=400, detail=f"Directory not found: {src}")

    evtx_files = list(src.rglob("*.evtx"))
    if not evtx_files:
        raise HTTPException(status_code=400, detail="No .evtx files found in that directory.")

    job_id = str(uuid.uuid4())
    storage.create_job_dirs(job_id)

    for evtx in evtx_files:
        safe_name = evtx.name
        storage.save_upload(job_id, safe_name, evtx.read_bytes())

    logger.info("Job %s created from directory %s with %d file(s)", job_id, src, len(evtx_files))

    return JobResponse(
        job_id=job_id,
        status=JobStatus.pending,
        message=f"{len(evtx_files)} file(s) loaded from {src}. POST /api/jobs/{job_id}/analyze to start scan.",
    )


def _sanitize_report(html: bytes) -> bytes:
    """Strip Hayabusa branding from the HTML report before serving."""
    import re
    text = html.decode("utf-8", errors="replace")

    # Replace the falcon logo with a branded header
    branded_header = """
<div style="
    background: #1a1a2e;
    color: #ffffff;
    padding: 40px 48px 32px 48px;
    margin-bottom: 32px;
    border-bottom: 4px solid #e8b200;
">
    <div style="font-size: 11px; letter-spacing: 3px; text-transform: uppercase; color: #e8b200; margin-bottom: 10px;">
        EY &bull; Threat Intelligence
    </div>
    <h1 style="margin: 0 0 8px 0; font-size: 36px; font-weight: 700; letter-spacing: -0.5px;">
        EY AgentX Report
    </h1>
    <p style="margin: 0; font-size: 14px; color: #aaaaaa; line-height: 1.6;">
        Windows Event Log Analysis &bull; Powered by Hayabusa Detection Engine
    </p>
</div>"""
    text = re.sub(r'<img\s+id="logo"[^>]*>', branded_header, text)

    # Remove the full-page background image from body{} CSS, replace with plain white
    text = re.sub(
        r'background-image:\s*url\("data:image/[^"]+"\);',
        'background-color: #f9f9f9;',
        text
    )

    # Remove "Hayabusa" and "ハヤブサ" text references from visible content
    text = text.replace("Hayabusa", "EY-chatAgentX")
    text = text.replace("hayabusa", "EY-chatAgentX")
    text = text.replace("ハヤブサ", "")

    return text.encode("utf-8")


@app.get("/api/jobs/{job_id}/report")
async def download_report(job_id: str):
    """Return the sanitized HTML results report (csv-timeline scans only)."""
    _job_must_exist(job_id)

    if not storage.report_exists(job_id):
        raise HTTPException(
            status_code=404,
            detail="HTML report not available. Reports are generated for csv-timeline scans only. Run an analyze first.",
        )

    report_bytes = _sanitize_report(storage.read_report_bytes(job_id))

    return Response(
        content=report_bytes,
        media_type="text/html",
        headers={"Content-Disposition": f'attachment; filename="report-{job_id}.html"'},
    )


@app.get("/api/logs")
async def get_logs(lines: int = 50):
    """Return the last N lines of the agent log (prompt → JSON history)."""
    if not LOG_FILE.exists():
        return {"logs": []}
    all_lines = LOG_FILE.read_text(encoding="utf-8").splitlines()
    return {"logs": all_lines[-lines:]}


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "hayabusa_binary": str(config.HAYABUSA_BINARY),
        "binary_exists": config.HAYABUSA_BINARY.exists(),
        "rules_dir": str(config.RULES_DIR),
        "rules_exist": config.RULES_DIR.exists(),
    }
