"""Generate an answer with Ollama given retrieved context."""

from __future__ import annotations

import os

import httpx

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")


def generate(query: str, context: str, model: str | None = None) -> str:
    model = model or OLLAMA_MODEL
    prompt = f"""You are Shop's data assistant. Answer using only the context below.
If the context does not contain the answer, say "I don't know".
Always cite the source file.

Context:
{context}

Question: {query}

Answer:"""
    r = httpx.post(
        f"{OLLAMA_URL}/api/generate",
        json={"model": model, "prompt": prompt, "stream": False},
        timeout=120.0,
    )
    r.raise_for_status()
    return r.json()["response"]
