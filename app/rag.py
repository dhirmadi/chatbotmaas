import os
import asyncio
import hashlib
import uuid
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Iterable, Tuple

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from fastembed import TextEmbedding


def _env(name: str, default: Optional[str] = None) -> Optional[str]:
    val = os.getenv(name)
    return val if val is not None else default


COLLECTION_NAME = _env("QDRANT_COLLECTION", "mentor_docs")
QDRANT_HOST = _env("QDRANT_HOST", "qdrant")
QDRANT_PORT = int(_env("QDRANT_PORT", "6333"))
EMBEDDING_MODEL = _env("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
DOCS_DIR = _env("DOCS_DIR", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs")))
DISABLE_QDRANT = _env("DISABLE_QDRANT", "0") == "1"


@dataclass
class RAGHealth:
    ok: bool
    collection_exists: bool
    collection: str
    qdrant_host: str
    qdrant_port: int
    num_vectors: Optional[int] = None

    def model_dump(self) -> Dict[str, Any]:
        return {
            "ok": self.ok,
            "collection_exists": self.collection_exists,
            "collection": self.collection,
            "qdrant_host": self.qdrant_host,
            "qdrant_port": self.qdrant_port,
            "num_vectors": self.num_vectors,
        }


class RAGPipeline:
    def __init__(self) -> None:
        self.disable_qdrant: bool = DISABLE_QDRANT
        self.docs_dir = DOCS_DIR
        self.collection = COLLECTION_NAME
        self.client: Optional[QdrantClient] = None
        self.embedder = TextEmbedding(model_name=EMBEDDING_MODEL)

        if not self.disable_qdrant:
            self.client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)

    async def ensure_collection_exists(self) -> None:
        if self.disable_qdrant:
            return
        assert self.client is not None
        exists = self.client.collection_exists(collection_name=self.collection)
        if not exists:
            # Determine embedding dimension robustly
            try:
                dim = self.embedder._get_model_dimension()  # type: ignore[attr-defined]
            except Exception:
                dim = len(list(self.embedder.embed(["dimension-probe"]))[0])
            self.client.recreate_collection(
                collection_name=self.collection,
                vectors_config=qmodels.VectorParams(
                    size=dim,
                    distance=qmodels.Distance.COSINE,
                ),
            )

    async def health(self) -> RAGHealth:
        if self.disable_qdrant or self.client is None:
            return RAGHealth(
                ok=True,
                collection_exists=False,
                collection=self.collection,
                qdrant_host=QDRANT_HOST,
                qdrant_port=QDRANT_PORT,
                num_vectors=None,
            )
        try:
            exists = self.client.collection_exists(collection_name=self.collection)
            count = None
            if exists:
                info = self.client.get_collection(self.collection)
                count = int(info.points_count or 0)
            return RAGHealth(
                ok=True,
                collection_exists=bool(exists),
                collection=self.collection,
                qdrant_host=QDRANT_HOST,
                qdrant_port=QDRANT_PORT,
                num_vectors=count,
            )
        except Exception:  # noqa: BLE001
            return RAGHealth(
                ok=False,
                collection_exists=False,
                collection=self.collection,
                qdrant_host=QDRANT_HOST,
                qdrant_port=QDRANT_PORT,
            )

    async def auto_ingest_docs(self, force: bool = False) -> Dict[str, Any]:
        if self.disable_qdrant:
            return {"skipped": True, "reason": "DISABLE_QDRANT=1"}

        await self.ensure_collection_exists()
        chunks = self._load_docs_to_chunks(self.docs_dir)
        # tag as global
        for ch in chunks:
            ch["namespace"] = "global"
        ids, vectors, payloads = await self._embed_chunks(chunks)
        assert self.client is not None
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            lambda: self.client.upsert(
                collection_name=self.collection,
                points=qmodels.Batch(ids=ids, vectors=vectors, payloads=payloads),
            ),
        )
        return {"ingested_chunks": len(ids), "collection": self.collection}

    def _load_docs_to_chunks(self, root_dir: str) -> List[Dict[str, Any]]:
        chunks: List[Dict[str, Any]] = []
        if not os.path.isdir(root_dir):
            return chunks
        for dirpath, _, filenames in os.walk(root_dir):
            for fname in filenames:
                path = os.path.join(dirpath, fname)
                if fname.lower().endswith((".md", ".txt")):
                    text = self._read_text_file(path)
                    chunks.extend(self._chunk_text(text, source=path))
                elif fname.lower().endswith((".pdf", ".docx")):
                    try:
                        doc_text = self._read_with_docling(path)
                        chunks.extend(self._chunk_text(doc_text, source=path))
                    except Exception:
                        # Fallback: skip on failure; keep ingestion resilient
                        continue
        return chunks

    def _read_text_file(self, path: str) -> str:
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        except UnicodeDecodeError:
            with open(path, "r", encoding="latin-1") as f:
                return f.read()

    def _read_with_docling(self, path: str) -> str:
        # Optional dependency; use only if available
        try:
            from docling.document_converter import DocumentConverter  # type: ignore
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError("Docling not installed") from exc

        converter = DocumentConverter()
        result = converter.convert(path)
        return result.document.export_to_markdown()  # type: ignore[attr-defined]

    def _chunk_text(self, text: str, source: str, chunk_size: int = 800, overlap: int = 120) -> List[Dict[str, Any]]:
        cleaned = text.replace("\r\n", "\n").replace("\r", "\n").strip()
        parts: List[str] = []
        start = 0
        while start < len(cleaned):
            end = min(start + chunk_size, len(cleaned))
            parts.append(cleaned[start:end])
            if end == len(cleaned):
                break
            start = end - overlap
            if start < 0:
                start = 0
        out: List[Dict[str, Any]] = []
        for i, p in enumerate(parts):
            out.append({
                "text": p,
                "source": source,
                "chunk": i,
            })
        return out

    async def _embed_chunks(self, chunks: List[Dict[str, Any]]) -> Tuple[List[str], List[List[float]], List[Dict[str, Any]]]:
        texts = [c["text"] for c in chunks]
        loop = asyncio.get_event_loop()
        embeddings = await loop.run_in_executor(None, lambda: list(self.embedder.embed(texts)))
        ids: List[str] = []
        payloads: List[Dict[str, Any]] = []
        for c, vec in zip(chunks, embeddings):
            # Generate deterministic UUID from content hash (Qdrant requires UUID or unsigned int)
            content_hash = hashlib.sha256((c["source"] + str(c["chunk"])).encode("utf-8")).digest()
            # Use first 16 bytes of hash to create UUID (version 5 style)
            ident = str(uuid.UUID(bytes=content_hash[:16]))
            ids.append(ident)
            payloads.append({
                "text": c["text"],
                "source": c["source"],
                "chunk": c["chunk"],
                "namespace": c.get("namespace", "global"),
            })
        return ids, embeddings, payloads

    async def retrieve(self, question: str, top_k: int = 5, namespace: Optional[str] = None) -> Dict[str, Any]:
        if self.disable_qdrant or self.client is None:
            return {"chunks": [], "sources": []}
        query_vec = list(self.embedder.embed([question]))[0]
        loop = asyncio.get_event_loop()
        flt = None
        if namespace:
            flt = qmodels.Filter(should=[
                qmodels.FieldCondition(key="namespace", match=qmodels.MatchValue(value=namespace)),
                qmodels.FieldCondition(key="namespace", match=qmodels.MatchValue(value="global")),
            ])
        res = await loop.run_in_executor(
            None,
            lambda: self.client.search(
                collection_name=self.collection,
                query_vector=query_vec,
                with_payload=True,
                limit=top_k,
                query_filter=flt,
            ),
        )
        chunks: List[Dict[str, Any]] = []
        sources: List[str] = []
        for p in res:
            payload = p.payload or {}
            chunks.append({"text": payload.get("text", ""), "score": p.score or 0.0, "source": payload.get("source", ""), "chunk": payload.get("chunk", -1)})
            src = payload.get("source")
            if src and src not in sources:
                sources.append(src)
        return {"chunks": chunks, "sources": sources}

    async def ingest_texts(self, items: List[Dict[str, str]], namespace: str) -> Dict[str, Any]:
        # Ensure collection exists before attempting upsert
        await self.ensure_collection_exists()
        
        chunks: List[Dict[str, Any]] = []
        for it in items:
            for ch in self._chunk_text(it.get("text", ""), source=it.get("source", "upload")):
                ch["namespace"] = namespace
                chunks.append(ch)
        
        if not chunks:
            raise ValueError(f"No chunks generated from {len(items)} items")
        
        ids, vectors, payloads = await self._embed_chunks(chunks)
        assert self.client is not None
        
        # Debug logging for troubleshooting
        print(f"[RAG] Upserting {len(ids)} vectors to namespace '{namespace}'")
        if vectors:
            print(f"[RAG] Vector dimension: {len(vectors[0])}")
        
        loop = asyncio.get_event_loop()
        try:
            await loop.run_in_executor(
                None,
                lambda: self.client.upsert(
                    collection_name=self.collection,
                    points=qmodels.Batch(ids=ids, vectors=vectors, payloads=payloads),
                ),
            )
        except Exception as e:
            print(f"[RAG ERROR] Qdrant upsert failed: {e}")
            # Try to get collection info for debugging
            try:
                collection_info = self.client.get_collection(self.collection)
                expected_dim = collection_info.config.params.vectors.size  # type: ignore[attr-defined]
                actual_dim = len(vectors[0]) if vectors else 0
                print(f"[RAG ERROR] Expected vector size: {expected_dim}, actual: {actual_dim}")
            except Exception as e2:
                print(f"[RAG ERROR] Could not fetch collection info: {e2}")
            raise
        
        return {"ingested_chunks": len(ids), "namespace": namespace}

    async def delete_namespace(self, namespace: str) -> Dict[str, Any]:
        if self.disable_qdrant or self.client is None:
            return {"deleted": 0}
        flt = qmodels.Filter(must=[qmodels.FieldCondition(key="namespace", match=qmodels.MatchValue(value=namespace))])
        res = self.client.delete(collection_name=self.collection, points_selector=qmodels.FilterSelector(flt))
        return {"result": str(res.status)}


