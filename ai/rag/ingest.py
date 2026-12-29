"""Chunk docs, embed via Ollama, store in Qdrant.

Usage:
    uv run python -m ai.rag.ingest
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

import httpx
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
COLLECTION = "shop_docs"
DOCS_DIR = Path("docs")
CHUNK_SIZE = 500


def embed(text: str) -> list[float]:
    r = httpx.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": EMBED_MODEL, "prompt": text},
        timeout=60.0,
    )
    r.raise_for_status()
    return r.json()["embedding"]


def chunk_text(text: str, size: int = CHUNK_SIZE) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""
    for p in paragraphs:
        if len(current) + len(p) > size and current:
            chunks.append(current)
            current = p
        else:
            current = f"{current}\n\n{p}" if current else p
    if current:
        chunks.append(current)
    return chunks


def main() -> None:
    client = QdrantClient(url=QDRANT_URL)

    probe = embed("probe")
    dim = len(probe)
    print(f"📐 Embedding dimension: {dim}")

    collections = {c.name for c in client.get_collections().collections}
    if COLLECTION in collections:
        client.delete_collection(COLLECTION)
    client.create_collection(
        collection_name=COLLECTION,
        vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
    )
    print(f"✅ Collection '{COLLECTION}' created")

    docs = sorted(DOCS_DIR.glob("**/*.md"))
    if not docs:
        print(f"⚠️  No .md files found in {DOCS_DIR}")
        return

    points: list[PointStruct] = []
    for doc in docs:
        text = doc.read_text(encoding="utf-8")
        chunks = chunk_text(text)
        for i, chunk in enumerate(chunks):
            vector = embed(chunk)
            point_id = int(hashlib.md5(f"{doc}:{i}".encode()).hexdigest()[:8], 16)
            points.append(
                PointStruct(
                    id=point_id,
                    vector=vector,
                    payload={"source": str(doc), "chunk_index": i, "text": chunk},
                )
            )
        print(f"   ✅ {doc.name}: {len(chunks)} chunk(s)")

    client.upsert(collection_name=COLLECTION, points=points)
    print(f"\n🎉 Indexed {len(points)} chunk(s) from {len(docs)} doc(s)")


if __name__ == "__main__":
    main()
