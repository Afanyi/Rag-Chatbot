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
        (ohne externes LLM, komplett lokal; Antwort enthält kein '#')
        """
        contexts = self.retrieve(question, top_k=top_k)

        if not contexts:
            answer_text = (
                "Ich konnte in den HR-Dokumenten leider nichts Passendes finden. "
                "Bitte formuliere deine Frage eventuell etwas anders."
            )
            # Sicherheit: garantiert kein '#' im Antworttext
            answer_text = answer_text.replace("#", "")
            return {
                "answer": answer_text,
                "sources": [],
            }

        lines: List[str] = []
        lines.append("Antwort aus den HR-Dokumenten (lokale RAG-Engine):")
        lines.append("")
        lines.append("Die folgenden Abschnitte enthalten Informationen zu deiner Frage:")
        lines.append("")

        sources: List[Dict[str, Any]] = []

        for idx, ctx in enumerate(contexts, start=1):
            meta = ctx["metadata"] or {}
            source = meta.get("source", "unbekannte Quelle")
            chunk_idx = meta.get("chunk_index", "?")

            raw_text = ctx.get("text", "") or ""
            # Entfernt alle '#' aus dem Chunk-Text (z.B. aus Markdown-Überschriften)
            cleaned_text = raw_text.replace("#", "").strip()

            # Auch in der Quellenangabe keine '#'
            clean_source = str(source).replace("#", "").strip()

            lines.append(f"{idx}. Auszug aus {clean_source}, Abschnitt {chunk_idx}:")
            lines.append(cleaned_text)
            lines.append("")

            sources.append(
                {
                    "label": str(idx),
                    "source": clean_source,
                    "chunk_index": chunk_idx,
                    "distance": ctx["distance"],
                }
            )

        answer_text = "\n".join(lines)
        # Zusätzliche Sicherheit: falls irgendwo doch noch ein '#' vorkommen sollte
        answer_text = answer_text.replace("#", "")

        return {
            "answer": answer_text,
            "sources": sources,
        }
