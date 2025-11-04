import asyncio
from .rag import RAGPipeline


async def _run() -> None:
    rag = RAGPipeline()
    await rag.ensure_collection_exists()
    report = await rag.auto_ingest_docs(force=True)
    print(report)


if __name__ == "__main__":
    asyncio.run(_run())


