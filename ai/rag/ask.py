"""One-shot RAG: retrieve + generate.

Usage:
    uv run python -m ai.rag.ask "What is the daily revenue?"
"""

from __future__ import annotations

import sys

from .generate import generate
from .retrieve import retrieve


def main() -> None:
    query = " ".join(sys.argv[1:])
    if not query:
        query = input("❓ Question: ")

    hits = retrieve(query, k=3)
    if not hits:
        print("❌ No context found. Run: uv run python -m ai.rag.ingest")
        return

    context = "\n\n---\n\n".join(f"[{h['source']}]\n{h['text']}" for h in hits)

    print(f"\n📚 Retrieved {len(hits)} chunk(s):")
    for h in hits:
        print(f"   - {h['source']} (score={h['score']:.3f})")

    print("\n🤖 Generating answer...\n")
    answer = generate(query, context)
    print(answer)


if __name__ == "__main__":
    main()
