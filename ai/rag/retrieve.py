"""Retrieve top-k chunks from Qdrant for a query."""

from __future__ import annotations

import os
import sys

import httpx
from qdrant_client import QdrantClient

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
COLLECTION = "shop_docs"


def embed(text: str) -> list[float]:
    r = httpx.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": EMBED_MODEL, "prompt": text},
        timeout=60.0,
    )
    r.raise_for_status()
    return r.json()["embedding"]


def retrieve(query: str, k: int = 5) -> list[dict]:
    client = QdrantClient(url=QDRANT_URL)
    query_vec = embed(query)
    hits = client.search(
        collection_name=COLLECTION,
        query_vector=query_vec,
        limit=k,
    )
    return [
        {
            "score": h.score,
            "source": h.payload.get("source"),
            "text": h.payload.get("text"),
        }
        for h in hits
    ]


def main() -> None:
    query = " ".join(sys.argv[1:]) or "What is the revenue?"
    results = retrieve(query, k=3)
    print(f"🔍 Query: {query}\n")
    if not results:
        print("⚠️  No results. Run: uv run python -m ai.rag.ingest")
        return
    for i, r in enumerate(results, 1):
        print(f"[{i}] score={r['score']:.3f}  source={r['source']}")
        print(f"    {r['text'][:200]}...\n")


if __name__ == "__main__":
    main()
