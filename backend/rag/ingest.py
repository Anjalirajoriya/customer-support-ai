"""
ingest.py — Load knowledge_base PDFs, split into chunks, embed, and store in ChromaDB.
Run this once (and again any time you add/change PDFs) with:
    python rag/ingest.py
"""

import os
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
import chromadb

KB_FOLDER = os.path.join(os.path.dirname(__file__), "..", "knowledge_base")
CHROMA_PATH = os.path.join(os.path.dirname(__file__), "..", "vectorstore", "chroma_db")
CHUNK_SIZE = 800        # characters per chunk
CHUNK_OVERLAP = 100     # overlap between chunks so context isn't cut mid-thought

embedder = SentenceTransformer("all-MiniLM-L6-v2")

client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = client.get_or_create_collection(name="knowledge_base")


def load_pdf_text(filepath):
    reader = PdfReader(filepath)
    text = ""
    for page in reader.pages:
        text += page.extract_text() + "\n"
    return text


def chunk_text(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return [c.strip() for c in chunks if c.strip()]


def ingest():
    if not os.path.isdir(KB_FOLDER):
        print(f"No knowledge_base folder found at {KB_FOLDER}")
        return

    pdf_files = [f for f in os.listdir(KB_FOLDER) if f.lower().endswith(".pdf")]
    if not pdf_files:
        print("No PDFs found in knowledge_base/. Add your PDFs first.")
        return

    all_ids, all_docs, all_metadatas = [], [], []
    chunk_counter = 0

    for filename in pdf_files:
        filepath = os.path.join(KB_FOLDER, filename)
        print(f"Processing {filename}...")
        text = load_pdf_text(filepath)
        chunks = chunk_text(text)

        for chunk in chunks:
            all_ids.append(f"chunk_{chunk_counter}")
            all_docs.append(chunk)
            all_metadatas.append({"source": filename})
            chunk_counter += 1

        print(f"  -> {len(chunks)} chunks created")

    print(f"\nEmbedding {len(all_docs)} chunks total...")
    embeddings = embedder.encode(all_docs).tolist()

    # Clear any existing data before re-ingesting, so re-runs don't duplicate
    existing = collection.get()
    if existing["ids"]:
        collection.delete(ids=existing["ids"])

    collection.add(
        ids=all_ids,
        documents=all_docs,
        embeddings=embeddings,
        metadatas=all_metadatas,
    )

    print(f"\nDone. Stored {len(all_docs)} chunks from {len(pdf_files)} PDFs in ChromaDB.")


if __name__ == "__main__":
    ingest()