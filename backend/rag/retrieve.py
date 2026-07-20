"""
retrieve.py — Given a user query, find the most relevant chunks from the knowledge base.
Import and use this inside your agents (Phase 3+).
"""

import os
from sentence_transformers import SentenceTransformer
import chromadb

CHROMA_PATH = os.path.join(os.path.dirname(__file__), "..", "vectorstore", "chroma_db")

embedder = SentenceTransformer("all-MiniLM-L6-v2")
client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = client.get_or_create_collection(name="knowledge_base")


def retrieve(query, top_k=4, source_filter=None):
    """
    Returns a list of dicts: [{"text": ..., "source": ...}, ...]
    source_filter: optional list of filenames to restrict search to,
                   e.g. ["RefundPolicy.pdf", "Pricing.pdf"] for the Billing Agent.
    """
    query_embedding = embedder.encode([query]).tolist()

    where_clause = None
    if source_filter:
        where_clause = {"source": {"$in": source_filter}}

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=top_k,
        where=where_clause,
    )

    chunks = []
    docs = results["documents"][0] if results["documents"] else []
    metas = results["metadatas"][0] if results["metadatas"] else []

    for doc, meta in zip(docs, metas):
        chunks.append({"text": doc, "source": meta.get("source", "unknown")})

    return chunks


def format_context(chunks):
    """Turn retrieved chunks into a single context string for the LLM prompt."""
    if not chunks:
        return "No relevant information found in the knowledge base."
    parts = []
    for c in chunks:
        parts.append(f"[Source: {c['source']}]\n{c['text']}")
    return "\n\n".join(parts)


if __name__ == "__main__":
    # Quick manual test — run: python rag/retrieve.py
    test_queries = [
        "What is your refund policy?",
        "How long does shipping take?",
        "What warranty do laptops have?",
    ]
    for q in test_queries:
        print(f"\nQuery: {q}")
        results = retrieve(q, top_k=2)
        for r in results:
            print(f"  [{r['source']}] {r['text'][:150]}...")