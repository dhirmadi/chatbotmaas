import os
import json
import time
import traceback
from typing import Dict, Any, List

from .rag import RAGPipeline


UPLOADS_DIR = os.getenv("UPLOADS_DIR", "/data/uploads")
POLL_INTERVAL = float(os.getenv("WORKER_POLL_INTERVAL", "1.0"))
MAX_CONCURRENCY = int(os.getenv("WORKER_MAX_CONCURRENCY", "1"))


def _load_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _write_json(path: str, data: Dict[str, Any]) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(data))
    os.replace(tmp, path)


def process_job(job_path: str) -> None:
    jobs_dir = os.path.join(UPLOADS_DIR, "jobs")
    status_dir = os.path.join(UPLOADS_DIR, "status")
    try:
        job = _load_json(job_path)
        job_id = job.get("jobId")
        ns = job.get("namespace", "demo")
        files = job.get("files", [])

        _write_json(os.path.join(status_dir, f"{job_id}.json"), {"status": "running", "namespace": ns})

        rag = RAGPipeline()
        items: List[Dict[str, str]] = []
        for info in files:
            path = info.get("path")
            name = info.get("name") or os.path.basename(path)
            ext = os.path.splitext(name)[1].lower()
            text = ""
            if ext in {".md", ".txt"}:
                try:
                    with open(path, "r", encoding="utf-8") as rf:
                        text = rf.read()
                except UnicodeDecodeError:
                    with open(path, "r", encoding="latin-1", errors="ignore") as rf:
                        text = rf.read()
            elif ext in {".pdf", ".docx"}:
                try:
                    print(f"[WORKER] Processing document: {name}")
                    text = rag._read_with_docling(path)  # type: ignore[attr-defined]
                    print(f"[WORKER] Extracted {len(text)} characters from {name}")
                except Exception as e:
                    print(f"[WORKER ERROR] Failed to process {name}: {e}")
                    text = ""
            if text:
                items.append({"text": text, "source": name})
            else:
                print(f"[WORKER WARNING] No text extracted from {name}")

        report = {}
        if items:
            report = __import__("asyncio").get_event_loop().run_until_complete(rag.ingest_texts(items, namespace=ns))
        _write_json(os.path.join(status_dir, f"{job_id}.json"), {"status": "done", "report": report, "namespace": ns})

    except Exception as exc:
        err = f"{exc}\n{traceback.format_exc()}"
        try:
            job = _load_json(job_path)
            job_id = job.get("jobId", "unknown")
            ns = job.get("namespace", "demo")
        except Exception:
            job_id = os.path.splitext(os.path.basename(job_path))[0]
            ns = "demo"
        _write_json(os.path.join(status_dir, f"{job_id}.json"), {"status": "error", "error": err, "namespace": ns})
    finally:
        # Clean up: delete originals and job file
        try:
            job = _load_json(job_path)
            files = job.get("files", [])
            for info in files:
                path = info.get("path")
                if path and os.path.exists(path):
                    try:
                        os.remove(path)
                    except Exception:
                        pass
            # attempt to remove empty parent dir
            try:
                parent = os.path.dirname(files[0].get("path")) if files else None
                if parent and os.path.isdir(parent):
                    os.rmdir(parent)
            except Exception:
                pass
        except Exception:
            pass
        try:
            os.remove(job_path)
        except Exception:
            pass


def main() -> None:
    jobs_dir = os.path.join(UPLOADS_DIR, "jobs")
    status_dir = os.path.join(UPLOADS_DIR, "status")
    os.makedirs(jobs_dir, exist_ok=True)
    os.makedirs(status_dir, exist_ok=True)

    while True:
        try:
            # simple FIFO by mtime
            job_files = [
                os.path.join(jobs_dir, f)
                for f in os.listdir(jobs_dir)
                if f.endswith(".json")
            ]
            job_files.sort(key=lambda p: os.path.getmtime(p))
            if not job_files:
                time.sleep(POLL_INTERVAL)
                continue
            # process one at a time (MAX_CONCURRENCY placeholder for future)
            process_job(job_files[0])
        except Exception:
            time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()


