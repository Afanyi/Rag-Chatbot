import os
os.environ["ANONYMIZED_TELEMETRY"] = "false"
os.environ["CHROMA_DISABLE_TELEMETRY"] = "1"

from pathlib import Path
from typing import List, Dict, Any, Optional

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
        self.base_dir = base_dir
        self.chroma_path = (base_dir / Config.CHROMA_PATH).resolve()
        # Ordner mit den Markdown-Policies (wie im Ingest-Skript)
        self.docs_path = (base_dir / Config.DATA_PATH / "hr_policies").resolve()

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

    # === Hilfsfunktionen ===

    @staticmethod
    def _strip_hashes(text: str) -> str:
        """Entfernt '#' aus Text, damit im Frontend keine Markdown-Überschriften erscheinen."""
        return text.replace("#", "") if text else text

    def _extract_title_from_markdown(self, text: str, fallback: str) -> str:
        """
        Versucht einen sprechenden Titel aus Front Matter oder der ersten Überschrift zu lesen.
        Fällt ansonsten auf den übergebenen Dateinamen zurück.
        """
        lines = text.splitlines()
        # Front Matter: ---
        if lines and lines[0].strip().startswith("---"):
            for line in lines[1:]:
                s = line.strip()
                if s.startswith("---"):
                    break
                if ":" in s:
                    key, value = s.split(":", 1)
                    if key.strip().lower() == "title":
                        return value.strip().strip('"').strip("'")

        # Erste Markdown-Überschrift suchen
        for line in lines:
            s = line.strip()
            if s.startswith("#"):
                return s.lstrip("#").strip()

        return fallback

    # === Policy-Listing ===

    def list_policies(self) -> List[Dict[str, str]]:
        """
        Listet alle Policy-Markdown-Dateien auf, inkl. Titel.
        Wird vom API-Level genutzt, um die Policy-Liste anzuzeigen.
        """
        policies: List[Dict[str, str]] = []

        if not self.docs_path.exists():
            return policies

        for path in sorted(self.docs_path.rglob("*.md")):
            try:
                text = path.read_text(encoding="utf-8")
            except Exception:
                continue

            doc_id = path.name
            title = self._extract_title_from_markdown(text, fallback=doc_id)
            policies.append(
                {
                    "doc_id": doc_id,
                    "title": title,
                    "path": str(path),
                }
            )

        return policies

    # === Retrieval + Answer-Logik ===

    def retrieve(
        self,
        question: str,
        top_k: int = 5,
        policy_doc_ids: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Gibt die top_k Chunks mit Metadaten zurück.
        Wenn policy_doc_ids gesetzt ist, werden nur Chunks aus den
        entsprechenden Dateien berücksichtigt (Filter nach Dateiname).
        """
        query_embedding = self.embedding_model.encode([question]).tolist()

        # Wir holen ein paar mehr Ergebnisse, damit sich das Filtern lohnt
        n_results = max(top_k, 10)

        result = self.collection.query(
            query_embeddings=query_embedding,
            n_results=n_results,
        )

        docs = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        contexts: List[Dict[str, Any]] = []
        for doc, meta, dist in zip(docs, metadatas, distances):
            contexts.append(
                {
                    "text": doc,
                    "metadata": meta or {},
                    "distance": dist,
                }
            )

        # Optional nach Policy-Dateinamen filtern
        if policy_doc_ids:
            normalized_ids = {pid.lower() for pid in policy_doc_ids}
            filtered: List[Dict[str, Any]] = []
            for ctx in contexts:
                meta = ctx.get("metadata") or {}
                source_path = str(meta.get("source", ""))
                filename = os.path.basename(source_path).lower()
                doc_id_meta = str(meta.get("doc_id", filename)).lower()

                if filename in normalized_ids or doc_id_meta in normalized_ids:
                    filtered.append(ctx)

            contexts = filtered

        # nur die top_k zurückgeben
        return contexts[:top_k]

    def answer(
        self,
        question: str,
        top_k: int = 5,
        policy_doc_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Baut eine lesbare Antwort + Quellenangaben aus den Chunks.
        (ohne externes LLM, komplett lokal; Antwort enthält kein '#')
        """
        contexts = self.retrieve(
            question=question,
            top_k=top_k,
            policy_doc_ids=policy_doc_ids,
        )

        if not contexts:
            answer_text = (
                "Ich konnte in den Dokumenten leider nichts Passendes finden. "
                "Bitte formuliere deine Frage eventuell etwas anders "
                "oder wähle andere Policies aus."
            )
            answer_text = self._strip_hashes(answer_text)
            return {
                "answer": answer_text,
                "sources": [],
            }

        lines: List[str] = []
        lines.append("Antwort aus den vorhandenen Richtlinien:")
        lines.append("")
        lines.append("Die folgenden Abschnitte enthalten Informationen zu deiner Frage:")
        lines.append("")

        sources: List[Dict[str, Any]] = []

        for idx, ctx in enumerate(contexts, start=1):
            meta = ctx.get("metadata") or {}
            source = meta.get("source", "unbekannte Quelle")
            chunk_idx = meta.get("chunk_index", "?")

            raw_text = ctx.get("text", "") or ""
            cleaned_text = self._strip_hashes(raw_text).strip()

            # Quelle ebenfalls „säubern“
            clean_source = self._strip_hashes(str(source)).strip()

            lines.append(f"{idx}. Auszug aus {clean_source}, Abschnitt {chunk_idx}:")
            lines.append(cleaned_text)
            lines.append("")

            sources.append(
                {
                    "label": str(idx),
                    "source": clean_source,
                    "chunk_index": chunk_idx,
                    "distance": ctx.get("distance"),
                }
            )

        answer_text = "\n".join(lines)
        answer_text = self._strip_hashes(answer_text)

        return {
            "answer": answer_text,
            "sources": sources,
        }
