import os
os.environ["ANONYMIZED_TELEMETRY"] = "false"
os.environ["CHROMA_DISABLE_TELEMETRY"] = "1"

from pathlib import Path
from typing import List, Dict, Any, Optional
import re

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
import requests

from config import Config


class RAGEngine:
    """
    RAG-Engine mit support Ollama (LLM local kostenlos):
    - embedded die Frage
    - holt relevante Chunks aus Chroma
    - generiert eine natürliche Antwort mit Ollama (wenn aktiviert)
    - fallback auf einfache Konkatenation, wenn Ollama deaktiviert ist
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

        # Ollama-Konfiguration
        self.ollama_enabled = Config.OLLAMA_ENABLED
        self.ollama_base_url = Config.OLLAMA_BASE_URL
        self.ollama_model = Config.OLLAMA_MODEL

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

        # Wir holen mehr Ergebnisse für besseres Matching, besonders bei multilingualen Dokumenten
        n_results = max(top_k * 2, 15)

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

        # Sortiere nach distance (niedrigere = besser) und filtere sehr schlechte Matches
        contexts.sort(key=lambda x: x.get("distance", 1.0))
        
        # Filtere Chunks mit distance > 0.8 (zu schlecht)
        filtered_contexts = [ctx for ctx in contexts if ctx.get("distance", 1.0) < 0.8]
        
        # Falls nach Filterung zu wenig übrig bleibt, nimm die besten
        if len(filtered_contexts) < top_k:
            filtered_contexts = contexts[:top_k]
        
        # nur die top_k zurückgeben
        return filtered_contexts[:top_k]

    def _clean_markdown_text(self, text: str) -> str:
        """
        Nettoie le texte Markdown pour une lecture plus fluide.
        - Supprime les balises markdown excessives
        - Nettoie les listes
        - Supprime les caractères spéciaux inutiles
        """
        if not text:
            return text
        
        # Entfernt die Hash-Tags für Titel, aber behält den Text
        text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)
        
        # Reinigt die Markdown-Tags (behält den Inhalt)
        text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)  # **bold** -> bold
        text = re.sub(r'\*([^*]+)\*', r'\1', text)  # *italic* -> italic
        
        # Reinigt die Markdown-Links [text](url) -> text
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
        
        # Entfernt Markdown-Listen-Markierungen am Anfang (aber behält den Inhalt)
        text = re.sub(r'^[\s]*[-*+]\s+', '', text, flags=re.MULTILINE)
        
        # Reinigt die mehrfach leeren Zeilen
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r' {2,}', ' ', text)
        
        # Entfernt leere Zeilen am Anfang und Ende
        lines = [line for line in text.split('\n') if line.strip() or line == '']
        # Entfernt leere Zeilen am Anfang
        while lines and not lines[0].strip():
            lines.pop(0)
        # Entfernt leere Zeilen am Ende
        while lines and not lines[-1].strip():
            lines.pop()
        
        return '\n'.join(lines).strip()

    def _format_fallback_answer(self, question: str, contexts: List[Dict[str, Any]]) -> str:
        """
        Formatiert eine saubere Antwort, auch wenn Ollama deaktiviert ist.
        Erstellt eine strukturierte und lesbare Antwort aus den Chunks.
        """
        if not contexts:
            return "Ich konnte in den Dokumenten leider nichts Passendes finden."
        
        # Gruppiert die Chunks nach Quelle und reinigt sie
        chunks_by_source: Dict[str, List[str]] = {}
        source_names: List[str] = []
        seen_texts: set = set()  # Um doppelte Texte zu vermeiden
        
        for ctx in contexts:
            meta = ctx.get("metadata") or {}
            source = meta.get("source", "unbekannte Quelle")
            
            # Extrahiert nur den Dateinamen (ohne Pfad)
            clean_source = os.path.basename(str(source)).strip()
            clean_source = self._strip_hashes(clean_source)
            if clean_source.endswith(".md"):
                clean_source = clean_source[:-3]
            
            raw_text = ctx.get("text", "") or ""
            cleaned_text = self._clean_markdown_text(raw_text)
            
            # Verhindert doppelte Texte
            if cleaned_text and cleaned_text not in seen_texts:
                seen_texts.add(cleaned_text)
                if clean_source not in chunks_by_source:
                    chunks_by_source[clean_source] = []
                    if clean_source not in source_names:
                        source_names.append(clean_source)
                chunks_by_source[clean_source].append(cleaned_text)
        
        # Konstruiert die Antwort strukturiert und natürlich
        lines: List[str] = []
        
        # Nimmt die besten Chunks (die ersten sind die am relevantesten)
        all_chunks: List[str] = []
        for source_name in source_names:
            all_chunks.extend(chunks_by_source[source_name][:2])  # Max 2 chunks par source
        
        # Hauptantwort: Kombiniert die am relevantesten Chunks
        if all_chunks:
            main_chunk = all_chunks[0]
            # Entfernt wiederholende Abschnittstitel und nettoie le texte
            main_chunk = re.sub(r'^[A-Z][^:]*:\s*', '', main_chunk, flags=re.MULTILINE)
            # Supprime les lignes vides en début
            main_chunk = '\n'.join([line for line in main_chunk.split('\n') if line.strip()])
            lines.append(main_chunk.strip())
        
        # Fügt zusätzliche Details kompakt hinzu (nur wenn pertinent)
        if len(all_chunks) > 1:
            additional_info = []
            main_text = '\n'.join(lines).lower()
            
            for chunk in all_chunks[1:]:
                # Extrahiert nur die wichtigen Informationen (vermeidet Titel et répétitions)
                chunk_lines = chunk.split('\n')
                for line in chunk_lines:
                    line_clean = line.strip()
                    # Ignoriere les lignes trop courtes, les titres, et les répétitions
                    if (line_clean and 
                        len(line_clean) > 25 and 
                        not line_clean.endswith(':') and
                        line_clean.lower() not in main_text and
                        not line_clean.startswith('#')):
                        additional_info.append(line_clean)
                        if len(additional_info) >= 3:  # Max 3 lignes supplémentaires
                            break
                if len(additional_info) >= 3:
                    break
            
            if additional_info:
                lines.append("")
                for info in additional_info:
                    lines.append(f"• {info}")
        
        # Quellen werden nicht im Text hinzugefügt, da sie bereits in der UI als Badges angezeigt werden
        answer_text = "\n".join(lines)
        # Reinigt die mehrfach leeren Zeilen
        answer_text = re.sub(r'\n{3,}', '\n\n', answer_text)
        return self._strip_hashes(answer_text).strip()

    def _post_process_answer(self, answer: str) -> str:
        """
        Post-processing zum Reinigen und Strukturieren der Antwort:
        - Entfernt die Wiederholungen
        - Verbessert die Struktur
        - Reinigt das Formatierung
        """
        if not answer:
            return answer

        # Entfernt die mehrfach leeren Zeilen
        lines = [line.strip() for line in answer.split("\n") if line.strip()]
        
        # Fügt Zeilenumbrüche hinzu
        cleaned = []
        prev_was_heading = False
        
        for i, line in enumerate(lines):
            # Erkennt die Titel (kurze Zeilen, oft in Großbuchstaben oder mit ":")
            is_heading = (
                len(line) < 60 and 
                (line.endswith(":") or line.isupper() or 
                 (i > 0 and len(lines[i-1]) > 60))
            )
            
            if is_heading and not prev_was_heading and cleaned:
                cleaned.append("")  # Leere Zeile vor einem Titel (um doppelte Titel zu vermeiden)  
            
            cleaned.append(line)
            prev_was_heading = is_heading
        
        return "\n".join(cleaned)

    def _generate_with_ollama(self, question: str, contexts: List[Dict[str, Any]]) -> Optional[str]:
        """
        Generiert eine natürliche, strukturierte Antwort mit Ollama aus den abgerufenen Chunks.
        Gibt None zurück, wenn Ollama nicht verfügbar ist oder bei einem Fehler.
        """
        if not self.ollama_enabled:
            return None

        # Konstruiert den Kontext aus den Chunks - besser strukturiert
        context_parts = []
        for idx, ctx in enumerate(contexts, start=1):
            meta = ctx.get("metadata") or {}
            source = meta.get("source", "unbekannte Quelle")
            chunk_text = ctx.get("text", "").strip()
            source_name = os.path.basename(source)
            
            # Strukturierter Kontext mit klarer Quelle
            context_parts.append(
                f"=== Quelle {idx}: {source_name} ===\n{chunk_text}\n"
            )

        context_text = "\n".join(context_parts)

        # Sehr strukturierter und präziser Prompt für RAG
        # WICHTIG: Der Kontext kann auf Deutsch oder Englisch sein, aber die Antwort soll immer auf Deutsch sein
        prompt = f"""Du bist ein präziser HR-Assistent, der Fragen zu Unternehmensrichtlinien basierend auf offiziellen Dokumenten beantwortet.

WICHTIGE REGELN:
1. Verwende NUR die Informationen aus dem bereitgestellten Kontext
2. Sei präzise und faktisch - keine Spekulationen oder allgemeine Aussagen
3. Strukturiere deine Antwort klar:
   - Beginne mit einer direkten, kurzen Antwort (1-2 Sätze)
   - Dann Details in klaren Absätzen
   - Verwende Aufzählungen wenn mehrere Punkte relevant sind
4. Wenn Informationen fehlen, sage das explizit
5. Keine Phrasen wie "laut den Dokumenten" oder "basierend auf" - sei direkt
6. Keine Wiederholungen - jede Information nur einmal
7. WICHTIG: Antworte IMMER auf Deutsch, auch wenn der Kontext auf Englisch ist

KONTEXT AUS DEN DOKUMENTEN (kann auf Deutsch oder Englisch sein):
{context_text}

FRAGE DES BENUTZERS: {question}

ANTWORT (strukturiert, präzise, faktisch, auf Deutsch):"""

        try:
            response = requests.post(
                f"{self.ollama_base_url}/api/generate",
                json={
                    "model": self.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,  # Niedriger für mehr Fakten, weniger "Blabla"
                        "top_p": 0.8,  # Fokussierter
                        "top_k": 40,  # Weniger Variation
                    }
                },
                timeout=45  # Mehr Zeit für bessere Antworten
            )
            response.raise_for_status()
            result = response.json()
            raw_answer = result.get("response", "").strip()
            
            # Post-processing zum Verbessern der Struktur
            processed_answer = self._post_process_answer(raw_answer)
            
            return processed_answer
        except requests.exceptions.RequestException as e:
            # Bei Fehler wird geloggt, aber die einfache Konkatenation wird fortgesetzt
            print(f"Ollama nicht verfügbar oder Fehler: {e}")
            return None

    def answer(
        self,
        question: str,
        top_k: int = 5,
        policy_doc_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Baut eine lesbare Antwort + Quellenangaben aus den Chunks.
        Verwendet Ollama, wenn aktiviert, sonst fallback auf einfache Konkatenation.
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

        # Versucht zuerst mit Ollama, wenn aktiviert
        ollama_answer = self._generate_with_ollama(question, contexts)
        
        if ollama_answer:
            # Antwort generiert von Ollama - format natürlicher und strukturierter
            answer_text = ollama_answer.strip()
            
            # Quellen werden nicht im Text hinzugefügt, da sie bereits in der UI als Badges angezeigt werden
        else:
            # Fallback: Formatierte Antwort ohne Ollama (propre et structurée)
            answer_text = self._format_fallback_answer(question, contexts)

        answer_text = self._strip_hashes(answer_text)

        # Konstruiert die Liste der Quellen für den Rückgabewert
        sources: List[Dict[str, Any]] = []
        for idx, ctx in enumerate(contexts, start=1):
            meta = ctx.get("metadata") or {}
            source = meta.get("source", "unbekannte Quelle")
            chunk_idx = meta.get("chunk_index", "?")
            
            # Extrahiere nur den Dateinamen (ohne Pfad)
            clean_source = os.path.basename(str(source)).strip()
            clean_source = self._strip_hashes(clean_source)
            # Entferne .md Erweiterung für bessere Lesbarkeit
            if clean_source.endswith(".md"):
                clean_source = clean_source[:-3]

            sources.append(
                {
                    "label": str(idx),
                    "source": clean_source,
                    "chunk_index": chunk_idx,
                    "distance": ctx.get("distance"),
                }
            )

        return {
            "answer": answer_text,
            "sources": sources,
        }
