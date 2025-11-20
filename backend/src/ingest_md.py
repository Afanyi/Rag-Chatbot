import os
os.environ["ANONYMIZED_TELEMETRY"] = "false"
os.environ["CHROMA_DISABLE_TELEMETRY"] = "1"

from pathlib import Path
from typing import List, Tuple

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

from config import Config


# === Paths ===
BASE_DIR = Path(__file__).resolve().parent  # Projektroot, in dem auch app.py liegt

DOCS_PATH = (BASE_DIR / Config.DATA_PATH / "hr_policies").resolve()
CHROMA_PATH = (BASE_DIR / Config.CHROMA_PATH).resolve()

# === Embedding Model (lokal, kein Cloud-Zwang) ===
if "/" in Config.EMBEDDING_MODEL:
    EMBEDDING_MODEL_NAME = Config.EMBEDDING_MODEL
else:
    EMBEDDING_MODEL_NAME = f"sentence-transformers/{Config.EMBEDDING_MODEL}"

embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)


def load_markdown_files(docs_path: Path) -> List[Tuple[str, str, dict]]:
    """
    Lädt alle .md Dateien aus docs_path.
    Rückgabe: Liste von (doc_id, text, metadata).
    """
    documents: List[Tuple[str, str, dict]] = []

    if not docs_path.exists():
        raise FileNotFoundError(f"Docs folder not found: {docs_path}")

    print("Files in docs_path:", list(docs_path.rglob("*.md")))
    for path in docs_path.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        if not text.strip():
            continue

        doc_id = str(path.relative_to(docs_path))  # z.B. "urlaub.md"
        metadata = {"source": str(path)}
        documents.append((doc_id, text, metadata))

    return documents


def simple_markdown_split(text: str, max_chars: int = 800) -> list[str]:
    """
    Sehr einfache Chunking-Logik:
    - Splittet grob über Überschriften / Leerzeilen
    - Packt Zeilen bis max_chars in einen Chunk
    """
    lines = text.splitlines()
    chunks: list[str] = []
    buffer: list[str] = []

    def flush_buffer():
        chunk_text = "\n".join(buffer).strip()
        if chunk_text:
            chunks.append(chunk_text)

    for line in lines:
        # Neue Sektion bei Überschrift
        if line.startswith("#"):
            if buffer:
                flush_buffer()
                buffer.clear()
            buffer.append(line)
            continue

        # wenn das Hinzufügen der Zeile den Chunk zu groß machen würde → flush
        tentative = "\n".join(buffer + [line])
        if len(tentative) > max_chars and buffer:
            flush_buffer()
            buffer.clear()

        buffer.append(line)

    if buffer:
        flush_buffer()

    return chunks


def get_chroma_collection():
    """
    Erstellt oder lädt eine persistente ChromaDB-Collection für HR-Policies.
    """
    CHROMA_PATH.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(
        path=str(CHROMA_PATH),
        settings=Settings(allow_reset=True),
    )

    collection = client.get_or_create_collection(
        name=Config.COLLECTION_NAME,
        metadata={"description": "HR / Business Insight markdown chunks"},
    )

    return collection


def ingest():
    """
    Markdown-Dateien laden, in Chunks splitten, Embeddings berechnen
    und in ChromaDB speichern.
    """
    collection = get_chroma_collection()
    docs = load_markdown_files(DOCS_PATH)

    if not docs:
        print(f"No .md files found in {DOCS_PATH}")
        return

    ids: list[str] = []
    contents: list[str] = []
    metadatas: list[dict] = []

    print(f"Found {len(docs)} markdown document(s). Chunking and embedding...")

    counter = 0
    for doc_id, text, base_meta in docs:
        chunks = simple_markdown_split(text)
        for i, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}::chunk-{i}"
            ids.append(chunk_id)
            contents.append(chunk)
            metadatas.append({**base_meta, "chunk_index": i})
            counter += 1

    print(f"Total chunks created: {counter}")

    if not contents:
        print("No chunks generated. Nothing to ingest.")
        return

    print("Computing embeddings...")
    embeddings = embedding_model.encode(contents, show_progress_bar=True).tolist()

    print("Upserting data into Chroma...")
    collection.upsert(
        ids=ids,
        documents=contents,
        embeddings=embeddings,
        metadatas=metadatas,
    )

    print("Ingestion completed successfully.")


if __name__ == "__main__":
    print(f"Looking for markdown files in: {DOCS_PATH}")
    ingest()
