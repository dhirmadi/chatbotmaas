import os
import json
import asyncio
from typing import List, Optional, Dict, Any, Tuple

from fastapi import FastAPI, HTTPException, Request, UploadFile, File, BackgroundTasks, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .rag import RAGPipeline, RAGHealth
from .litemaas_client import LiteMAASClient


APP_PORT = int(os.getenv("APP_PORT", "8080"))
AUTO_INGEST = os.getenv("AUTO_INGEST", "1") == "1"
TEST_MODE = os.getenv("TEST_MODE", "0") == "1"
MAX_MESSAGE_LENGTH = int(os.getenv("MAX_MESSAGE_LENGTH", "2000"))
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")
UPLOADS_DIR = os.getenv("UPLOADS_DIR", "/data/uploads")


app = FastAPI(title="Open Source Mentor Bot", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")


rag_pipeline: Optional[RAGPipeline] = None
llm_client: Optional[LiteMAASClient] = None
jobs: Dict[str, Dict[str, Any]] = {}


@app.on_event("startup")
async def on_startup() -> None:
    global rag_pipeline, llm_client
    llm_client = LiteMAASClient()
    rag_pipeline = RAGPipeline()

    if TEST_MODE:
        return

    try:
        await rag_pipeline.ensure_collection_exists()
        if AUTO_INGEST:
            await rag_pipeline.auto_ingest_docs()
    except Exception as exc:  # noqa: BLE001
        # Degrade gracefully so UI still loads; health endpoint will reflect the issue
        print(f"[startup] Non-fatal error: {exc}")


@app.get("/", response_class=HTMLResponse)
async def root() -> HTMLResponse:
    index_path = os.path.join(static_dir, "index.html")
    with open(index_path, "r", encoding="utf-8") as f:
        content = f.read()
    return HTMLResponse(content=content)


@app.get("/health")
async def health() -> Dict[str, Any]:
    global rag_pipeline
    if rag_pipeline is None:
        return {"ok": False, "error": "RAG not initialized"}
    status: RAGHealth = await rag_pipeline.health()
    return {"ok": status.ok, "details": status.model_dump()}


def _sanitize_input(text: str) -> str:
    import re
    text = re.sub(r"(?i)^(system:|assistant:|user:)\s*", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _namespace_from_host(request: Request) -> str:
    host = request.headers.get("host", "demo")
    sub = host.split(":")[0].split(".")[0]
    # sanitize
    import re
    sub = re.sub(r"[^a-zA-Z0-9_-]", "", sub) or "demo"
    return sub


@app.post("/api/ask")
async def ask(payload: Dict[str, Any], request: Request) -> Dict[str, Any]:
    global rag_pipeline, llm_client
    if rag_pipeline is None or llm_client is None:
        raise HTTPException(status_code=500, detail="Service not ready")

    message: str = _sanitize_input((payload or {}).get("message", ""))
    if not message:
        raise HTTPException(status_code=400, detail="'message' is required")
    if len(message) > MAX_MESSAGE_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=f"Message too long (max {MAX_MESSAGE_LENGTH} characters)"
        )

    # Retrieve context
    ns = _namespace_from_host(request)
    try:
        retrieval = await rag_pipeline.retrieve(question=message, top_k=5, namespace=ns)
    except Exception as exc:  # noqa: BLE001
        retrieval = {"chunks": [], "sources": [], "error": str(exc)}

    # If nothing retrieved, try auto-ingesting once and retry
    if not retrieval.get("chunks") and AUTO_INGEST and not TEST_MODE:
        try:
            await rag_pipeline.ensure_collection_exists()
            await rag_pipeline.auto_ingest_docs()
            retrieval = await rag_pipeline.retrieve(question=message, top_k=5, namespace=ns)
        except Exception:
            pass

    system_prompt = (
        "You are the Open Source Mentor Bot. You answer beginner questions about open source "
        "and Red Hat-style collaboration, using the provided context from the team's docs. "
        "Be concise, friendly, and actionable. When relevant, cite the specific source filenames."
    )
    context_text = "\n\n".join([c.get("text", "") for c in retrieval.get("chunks", [])])
    user_prompt = (
        f"Question: {message}\n\n"
        f"Context from docs:\n{context_text}\n\n"
        "Answer clearly. If context lacks an answer, say so and suggest where to look."
    )

    try:
        answer_text, debug_meta = await llm_client.chat(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]
        )
    except Exception as exc:  # noqa: BLE001
        # Surface debug info to UI even on failure
        llm_req = {
            "base_url": os.getenv("LITEMAAS_BASE_URL", ""),
            "model": os.getenv("LITEMAAS_MODEL", ""),
            "endpoint": "/v1/chat/completions" if os.getenv("LITEMAAS_USE_CHAT", "0") == "1" else "/v1/completions",
            "auth_present": bool(os.getenv("LITEMAAS_API_KEY")),
        }
        return JSONResponse(
            status_code=502,
            content={
                "answer": "",
                "sources": retrieval.get("sources", []),
                "debug": {
                    "llm_error": str(exc),
                    "llm": {"request": llm_req},
                    "retrieval": {
                        "num_chunks": len(retrieval.get("chunks", [])),
                        "sources": retrieval.get("sources", []),
                    },
                    "request": {
                        "question_chars": len(message),
                        "context_chars": len(context_text),
                    },
                },
            },
        )

    if not (answer_text or "").strip():
        answer_text = "No answer returned by LLM. Check configuration and logs."

    return {
        "answer": answer_text,
        "sources": retrieval.get("sources", []),
        "debug": {
            "llm": debug_meta,
            "retrieval": {
                "num_chunks": len(retrieval.get("chunks", [])),
                "sources": retrieval.get("sources", []),
            },
            "request": {
                "question_chars": len(message),
                "context_chars": len(context_text),
                "namespace": ns,
            },
        },
    }


@app.post("/api/ingest")
async def ingest() -> Dict[str, Any]:
    global rag_pipeline
    if rag_pipeline is None:
        raise HTTPException(status_code=500, detail="Service not ready")
    try:
        report = await rag_pipeline.auto_ingest_docs(force=True)
        return {"ok": True, "report": report}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}")


@app.post("/api/upload")
async def upload_docs(request: Request, background_tasks: BackgroundTasks, files: List[UploadFile] = File(...)) -> Dict[str, Any]:
    ns = _namespace_from_host(request)
    if not files or len(files) == 0:
        raise HTTPException(status_code=400, detail="No files uploaded")
    if len(files) > 5:
        raise HTTPException(status_code=400, detail="Too many files (max 5)")

    allowed_ext = {".md", ".txt", ".pdf", ".docx"}
    accepted: List[Dict[str, Any]] = []
    saved_files: List[Dict[str, Any]] = []

    import uuid, time
    job_id = str(uuid.uuid4())

    jobs_dir = os.path.join(UPLOADS_DIR, "jobs")
    inbox_dir = os.path.join(UPLOADS_DIR, "inbox", ns, job_id)
    status_dir = os.path.join(UPLOADS_DIR, "status")
    os.makedirs(jobs_dir, exist_ok=True)
    os.makedirs(inbox_dir, exist_ok=True)
    os.makedirs(status_dir, exist_ok=True)

    for f in files:
        name = f.filename or "upload"
        ext = os.path.splitext(name)[1].lower()
        if ext not in allowed_ext:
            continue
        content = await f.read()
        size = len(content)
        if size == 0 or size > 20 * 1024 * 1024:
            continue
        safe = name.replace("/", "_")
        path = os.path.join(inbox_dir, safe)
        with open(path, "wb") as wf:
            wf.write(content)
        accepted.append({"filename": name, "size": size})
        saved_files.append({"path": path, "name": name, "size": size})

    if not saved_files:
        raise HTTPException(status_code=400, detail="No valid files (allowed: md, txt, pdf, docx; size <= 20MB)")

    job_payload = {
        "jobId": job_id,
        "namespace": ns,
        "files": saved_files,
        "created_at": int(time.time()),
    }
    with open(os.path.join(jobs_dir, f"{job_id}.json"), "w", encoding="utf-8") as jf:
        jf.write(json.dumps(job_payload))
    with open(os.path.join(status_dir, f"{job_id}.json"), "w", encoding="utf-8") as sf:
        sf.write(json.dumps({"status": "queued", "namespace": ns}))

    return {"jobId": job_id, "accepted": accepted, "namespace": ns}


@app.get("/api/upload/{job_id}")
async def upload_status(job_id: str) -> Dict[str, Any]:
    status_path = os.path.join(UPLOADS_DIR, "status", f"{job_id}.json")
    if os.path.exists(status_path):
        with open(status_path, "r", encoding="utf-8") as f:
            return json.load(f)
    jobs_path = os.path.join(UPLOADS_DIR, "jobs", f"{job_id}.json")
    if os.path.exists(jobs_path):
        return {"status": "queued"}
    raise HTTPException(status_code=404, detail="job not found")


@app.post("/api/clear")
async def clear_namespace(request: Request) -> Dict[str, Any]:
    global rag_pipeline
    if rag_pipeline is None:
        raise HTTPException(status_code=500, detail="Service not ready")
    ns = _namespace_from_host(request)
    try:
        report = await rag_pipeline.delete_namespace(ns)
        return {"ok": True, "namespace": ns, "report": report}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Clear failed: {exc}")


