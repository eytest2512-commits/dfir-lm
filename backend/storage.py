"""
All file I/O goes through here.
To migrate to S3 later: reimplement these functions — callers don't change.
"""
from pathlib import Path
from typing import List
import shutil

from backend import config


def job_dir(job_id: str) -> Path:
    return config.JOBS_DIR / job_id


def evtx_dir(job_id: str) -> Path:
    return job_dir(job_id) / "evtx"


def output_dir(job_id: str) -> Path:
    return job_dir(job_id) / "output"


def output_csv(job_id: str) -> Path:
    return output_dir(job_id) / "timeline.csv"


def output_report(job_id: str) -> Path:
    return output_dir(job_id) / "report.html"


def report_exists(job_id: str) -> bool:
    return output_report(job_id).exists()


def read_report_bytes(job_id: str) -> bytes:
    return output_report(job_id).read_bytes()


def create_job_dirs(job_id: str) -> None:
    evtx_dir(job_id).mkdir(parents=True, exist_ok=True)
    output_dir(job_id).mkdir(parents=True, exist_ok=True)


def save_upload(job_id: str, filename: str, data: bytes) -> Path:
    dest = evtx_dir(job_id) / filename
    dest.write_bytes(data)
    return dest


def csv_exists(job_id: str) -> bool:
    return output_csv(job_id).exists()


def read_csv_bytes(job_id: str) -> bytes:
    return output_csv(job_id).read_bytes()


def delete_job(job_id: str) -> None:
    shutil.rmtree(job_dir(job_id), ignore_errors=True)


def list_evtx_files(job_id: str) -> List[Path]:
    d = evtx_dir(job_id)
    if not d.exists():
        return []
    return list(d.rglob("*.evtx"))
