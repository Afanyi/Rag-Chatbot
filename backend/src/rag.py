import os
os.environ["ANONYMIZED_TELEMETRY"] = "false"
os.environ["CHROMA_DISABLE_TELEMETRY"] = "1"

from pathlib import Path
from typing import List, Dict, Any

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

from config import Config


class RAGEngine:
    """
    Sehr einfache RAG-Engine:
    - embedded die Frage
    - holt relevante Chunks aus Chroma
    - baut eine Antwort aus diesen Chunks
    (ohne externes LLM, komplett lokal)
    """

    def __init__(self) -> None:
        base_dir = Path(__file__).resolve().parent
        self.chroma_path = (base_dir / Config.CHROMA_PATH).resolve()

        if "/" in Config.EMBEDDING_MODEL:
            model_name = Config.EMBEDDING_MODEL
        else:
            model_name = f"sentence-transformers/{Config.EMBEDDING_MODEL}"

        self.embedding_model = SentenceTransformer(model_name)

        self.client = chromadb.PersistentClient(
            path=str(self.chroma_path),
            settings=Settings(allow_reset=True),
        )
        self.collection = self.client.get_or_create_collection(
            name=Config.COLLECTION_NAME
        )

    def retrieve(self, question: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Gibt die top_k Chunks mit Metadaten zurück.
        """
        query_embedding = self.embedding_model.encode([question]).tolist()

        result = self.collection.query(
            query_embeddings=query_embedding,
            n_results=top_k,
        )

        docs = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        contexts: List[Dict[str, Any]] = []
        for doc, meta, dist in zip(docs, metadatas, distances):
            contexts.append(
                {
                    "text": doc,
                    "metadata": meta,
                    "distance": dist,
                }
            )

        return contexts

    def answer(self, question: str, top_k: int = 5) -> Dict[str, Any]:
        """
        Baut eine lesbare Antwort + Quellenangaben aus den Chunks.
        (Statt LLM wird nur Text zusammengefasst / concateniert.)
        """
        contexts = self.retrieve(question, top_k=top_k)

        if not contexts:
            return {
                "answer": (
                    "Ich konnte in den HR-Dokumenten leider nichts Passendes finden. "
                    "Bitte formuliere die Frage ggf. etwas anders."
                ),
                "sources": [],
            }

        # Antworttext generieren: einfache Erklärung + Zitate
        lines: List[str] = [
            "Hier sind relevante Ausschnitte aus den HR-/Business-Dokumenten:\n"
        ]

        sources: List[Dict[str, Any]] = []
        for idx, ctx in enumerate(contexts, start=1):
            meta = ctx["metadata"] or {}
            source = meta.get("source", "unbekannte Quelle")
            chunk_idx = meta.get("chunk_index", "?")

            lines.append(
                f"[{idx}] Auszug (Chunk {chunk_idx}) aus {source}:\n{ctx['text']}\n"
            )
            lines.append("-" * 40)

            sources.append(
                {
                    "label": f"[{idx}]",
                    "source": source,
                    "chunk_index": chunk_idx,
                    "distance": ctx["distance"],
                }
            )

        answer_text = "\n".join(lines)

        return {
            "answer": answer_text,
            "sources": sources,
        }
