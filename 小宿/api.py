"""FastAPI application for the local hackathon demo."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Dict

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from router import generate_report
from utils import OUTPUT_DIR, ROOT_DIR, ensure_dirs, now_stamp, safe_filename


app = FastAPI(title="AI招投标多智能体系统", version="1.0.0")


@app.on_event("startup")
def _startup() -> None:
    ensure_dirs()


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "service": "AI招投标多智能体系统"}


@app.post("/api/analyze")
async def analyze(tender_pdf: UploadFile = File(...), qualification_file: UploadFile = File(...)) -> JSONResponse:
    """Receive uploaded files, run Router, and return all Agent results."""

    ensure_dirs()
    upload_dir = OUTPUT_DIR / f"upload_{now_stamp()}"
    upload_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = upload_dir / f"{safe_filename(tender_pdf.filename)}{Path(tender_pdf.filename or '').suffix or '.pdf'}"
    qualification_path = upload_dir / f"{safe_filename(qualification_file.filename)}{Path(qualification_file.filename or '').suffix or '.xlsx'}"

    with pdf_path.open("wb") as handle:
        shutil.copyfileobj(tender_pdf.file, handle)
    with qualification_path.open("wb") as handle:
        shutil.copyfileobj(qualification_file.file, handle)

    report = generate_report(str(pdf_path), str(qualification_path), str(upload_dir / "report"))
    return JSONResponse(report)


@app.get("/api/demo")
def demo() -> JSONResponse:
    """Run the bundled demo data without requiring browser upload."""

    demo_pdf = ROOT_DIR / "demo_data" / "mock_tender.pdf"
    demo_qualification = ROOT_DIR / "demo_data" / "company_qualification.xlsx"
    report = generate_report(str(demo_pdf), str(demo_qualification))
    return JSONResponse(report)


@app.get("/download")
def download(path: str) -> FileResponse:
    """Download files generated under the local outputs directory."""

    target = Path(path).resolve()
    if OUTPUT_DIR.resolve() not in target.parents and target != OUTPUT_DIR.resolve():
        return JSONResponse({"error": "只允许下载outputs目录下的报告文件"}, status_code=403)
    return FileResponse(str(target), filename=target.name)


app.mount("/", StaticFiles(directory=str(ROOT_DIR / "static"), html=True), name="static")
