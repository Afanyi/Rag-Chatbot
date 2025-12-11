import os
os.environ["ANONYMIZED_TELEMETRY"] = "false"
os.environ["CHROMA_DISABLE_TELEMETRY"] = "1"

from pathlib import Path
from typing import List, Tuple, Dict, Optional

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


# === Hilfsfunktionen für Markdown / Front Matter ===

def parse_front_matter(text: str) -> Tuple[Dict[str, str], str]:
    """
    Liest optionales YAML-ähnliches Front Matter am Anfang der Datei:
    ---
    title: "XYZ"
    description: "ABC"
    ---
    Gibt (metadata_dict, rest_text) zurück.
    Wenn kein Front Matter vorhanden ist, metadata_dict = {}.
    """
    lines = text.splitlines()
    if not lines or not lines[0].strip().startswith("---"):
        return {}, text

    meta: Dict[str, str] = {}
    end_idx: Optional[int] = None

    for i in range(1, len(lines)):
        line = lines[i].strip()
        if line.startswith("---"):
            end_idx = i
            break
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip('"').strip("'")

    if end_idx is None:
        # kein gültiger Abschluss, Front Matter ignorieren
        return {}, text

    rest_text = "\n".join(lines[end_idx + 1 :])
    return meta, rest_text


def load_markdown_files(docs_path: Path) -> List[Tuple[str, str, dict]]:
    """
    Lädt alle .md Dateien aus docs_path (rekursiv).
    Rückgabe: Liste von (doc_id, text, metadata).
    """
    documents: List[Tuple[str, str, dict]] = []

    if not docs_path.exists():
        raise FileNotFoundError(f"Docs folder not found: {docs_path}")

    print("Files in docs_path:", list(docs_path.rglob("*.md")))
    for path in docs_path.rglob("*.md"):

        if path.name.lower() in {"question_intents.md"}:
            continue

        text = path.read_text(encoding="utf-8")
        if not text.strip():
            continue

        # Front Matter parsen
        fm_meta, body = parse_front_matter(text)

        doc_id = str(path.relative_to(docs_path))  # z.B. "urlaub.md" oder "hr/company_overview.md"
        base_meta: Dict[str, str] = {
            "source": str(path),
            "doc_id": doc_id,
        }
        # Front-Matter-Felder ergänzen
        base_meta.update(fm_meta)

        documents.append((doc_id, body, base_meta))

    return documents


def simple_markdown_split(text: str, max_chars: int = 800) -> List[Tuple[str, str]]:
    """
    Sehr einfache Chunking-Logik:
    - Splittet grob über Überschriften / Leerzeilen
    - Packt Zeilen bis max_chars in einen Chunk
    - Gibt Liste von (section_title, chunk_text) zurück.
      section_title ist z.B. "Working Hours" oder leer, falls keine Überschrift.
    """
    lines = text.splitlines()
    chunks: List[Tuple[str, str]] = []
    buffer: List[str] = []
    current_title: str = ""

    def flush_buffer():
        chunk_text = "\n".join(buffer).strip()
        if chunk_text:
            chunks.append((current_title, chunk_text))

    for line in lines:
        stripped = line.strip()

        # Neue Sektion bei Überschrift
        if stripped.startswith("#"):
            # bisherigen Buffer abschließen
            if buffer:
                flush_buffer()
                buffer.clear()

            # Überschrift als Titel extrahieren (ohne #)
            title = stripped.lstrip("#").strip()
            current_title = title
            buffer.append(stripped)
            continue

        tentative = "\n".join(buffer + [line])
        if len(tentative) > max_chars and buffer:
            # Chunk ist "voll" → flush und neu anfangen
            flush_buffer()
            buffer.clear()

        buffer.append(line)

    if buffer:
        flush_buffer()

    return chunks


def get_chroma_collection():
    """
    Erstellt oder lädt eine persistente ChromaDB-Collection für HR-Policies.
    Optionaler Reset: Wenn ENV-Var INGEST_RESET=1 gesetzt ist, wird die Collection geleert.
    """
    CHROMA_PATH.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(
        path=str(CHROMA_PATH),
        settings=Settings(allow_reset=True),
    )

    # Optional: komplette Collection resetten, z.B. bei Schema-/Datenänderungen
    if os.getenv("INGEST_RESET") == "1":
        print(f"INGEST_RESET=1 gesetzt → Collection '{Config.COLLECTION_NAME}' wird zurückgesetzt.")
        try:
            client.delete_collection(name=Config.COLLECTION_NAME)
        except Exception as exc:
            print("Hinweis: Konnte bestehende Collection nicht löschen (evtl. nicht vorhanden):", exc)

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

    ids: List[str] = []
    contents: List[str] = []
    metadatas: List[dict] = []

    print(f"Found {len(docs)} markdown document(s). Chunking and embedding...")

    counter = 0
    for doc_id, text, base_meta in docs:
        section_chunks = simple_markdown_split(text)
        if not section_chunks:
            # Fallback: gesamter Text als ein Chunk ohne Titel
            section_chunks = [("", text)]

        for i, (section_title, chunk) in enumerate(section_chunks):
            chunk_id = f"{doc_id}::chunk-{i}"
            ids.append(chunk_id)
            contents.append(chunk)

            meta = {
                **base_meta,
                "chunk_index": i,
            }
            if section_title:
                meta["section_title"] = section_title

            metadatas.append(meta)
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
