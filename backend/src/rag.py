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
    RAG Engine with Ollama support (local free LLM):
    - embeds the question
    - retrieves relevant chunks from Chroma
    - generates a natural answer with Ollama (if enabled)
    - falls back to simple concatenation if Ollama is disabled
    """

    def __init__(self) -> None:
        base_dir = Path(__file__).resolve().parent
        self.base_dir = base_dir
        self.chroma_path = (base_dir / Config.CHROMA_PATH).resolve()
        # Folder with Markdown policies (as in the ingest script)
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

        # Ollama configuration
        self.ollama_enabled = Config.OLLAMA_ENABLED
        self.ollama_base_url = Config.OLLAMA_BASE_URL
        self.ollama_model = Config.OLLAMA_MODEL

    # === Helper functions ===

    @staticmethod
    def _strip_hashes(text: str) -> str:
        """Removes '#' from text so that Markdown headings don't appear in the frontend."""
        return text.replace("#", "") if text else text

    def _extract_title_from_markdown(self, text: str, fallback: str) -> str:
        """
        Tries to read a meaningful title from Front Matter or the first heading.
        Otherwise falls back to the provided filename.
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

        # Search for first Markdown heading
        for line in lines:
            s = line.strip()
            if s.startswith("#"):
                return s.lstrip("#").strip()

        return fallback

    # === Policy Listing ===

    def list_policies(self) -> List[Dict[str, str]]:
        """
        Lists all policy Markdown files, including titles.
        Used by the API level to display the policy list.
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

    # === Retrieval + Answer Logic ===

    def retrieve(
        self,
        question: str,
        top_k: int = 5,
        policy_doc_ids: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Returns the top_k chunks with metadata.
        If policy_doc_ids is set, only chunks from the
        corresponding files are considered (filter by filename).
        """
        query_embedding = self.embedding_model.encode([question]).tolist()

        # We retrieve more results for better matching, especially with multilingual documents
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

        # Optional filter by policy filename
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

        # Sort by distance (lower = better) and filter very poor matches
        contexts.sort(key=lambda x: x.get("distance", 1.0))
        
        # Filter chunks with distance > 0.8 (too poor)
        filtered_contexts = [ctx for ctx in contexts if ctx.get("distance", 1.0) < 0.8]
        
        # If too few remain after filtering, take the best ones
        if len(filtered_contexts) < top_k:
            filtered_contexts = contexts[:top_k]
        
        # return only the top_k
        return filtered_contexts[:top_k]

    def _clean_markdown_text(self, text: str) -> str:
        """
        Cleans Markdown text for smoother reading.
        - Removes excessive markdown tags
        - Cleans lists
        - Removes unnecessary special characters
        """
        if not text:
            return text
        
        # Removes hash tags for titles, but keeps the text
        text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)
        
        # Cleans markdown tags (keeps the content)
        text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)  # **bold** -> bold
        text = re.sub(r'\*([^*]+)\*', r'\1', text)  # *italic* -> italic
        
        # Cleans markdown links [text](url) -> text
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
        
        # Removes markdown list markers at the beginning (but keeps the content)
        text = re.sub(r'^[\s]*[-*+]\s+', '', text, flags=re.MULTILINE)
        
        # Cleans multiple empty lines
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r' {2,}', ' ', text)
        
        # Removes empty lines at the beginning and end
        lines = [line for line in text.split('\n') if line.strip() or line == '']
        # Removes empty lines at the beginning
        while lines and not lines[0].strip():
            lines.pop(0)
        # Removes empty lines at the end
        while lines and not lines[-1].strip():
            lines.pop()
        
        return '\n'.join(lines).strip()

    def _format_fallback_answer(self, question: str, contexts: List[Dict[str, Any]]) -> str:
        """
        Formats a clean answer even when Ollama is disabled.
        Creates a structured and readable answer from the chunks.
        """
        if not contexts:
            return "I couldn't find anything relevant in the documents."
        
        # Groups chunks by source and cleans them
        chunks_by_source: Dict[str, List[str]] = {}
        source_names: List[str] = []
        seen_texts: set = set()  # To avoid duplicate texts
        
        for ctx in contexts:
            meta = ctx.get("metadata") or {}
            source = meta.get("source", "unknown source")
            
            # Extract only the filename (without path)
            clean_source = os.path.basename(str(source)).strip()
            clean_source = self._strip_hashes(clean_source)
            if clean_source.endswith(".md"):
                clean_source = clean_source[:-3]
            
            raw_text = ctx.get("text", "") or ""
            cleaned_text = self._clean_markdown_text(raw_text)
            
            # Prevents duplicate texts
            if cleaned_text and cleaned_text not in seen_texts:
                seen_texts.add(cleaned_text)
                if clean_source not in chunks_by_source:
                    chunks_by_source[clean_source] = []
                    if clean_source not in source_names:
                        source_names.append(clean_source)
                chunks_by_source[clean_source].append(cleaned_text)
        
        # Constructs the answer in a structured and natural way
        lines: List[str] = []
        
        # Takes the best chunks (the first ones are the most relevant)
        all_chunks: List[str] = []
        for source_name in source_names:
            all_chunks.extend(chunks_by_source[source_name][:2])  # Max 2 chunks per source
        
        # Main answer: Combines the most relevant chunks
        if all_chunks:
            main_chunk = all_chunks[0]
            # Removes repeating section titles and cleans the text
            main_chunk = re.sub(r'^[A-Z][^:]*:\s*', '', main_chunk, flags=re.MULTILINE)
            # Removes empty lines at the beginning
            main_chunk = '\n'.join([line for line in main_chunk.split('\n') if line.strip()])
            lines.append(main_chunk.strip())
        
        # Adds additional details compactly (only if relevant)
        if len(all_chunks) > 1:
            additional_info = []
            main_text = '\n'.join(lines).lower()
            
            for chunk in all_chunks[1:]:
                # Extracts only important information (avoids titles and repetitions)
                chunk_lines = chunk.split('\n')
                for line in chunk_lines:
                    line_clean = line.strip()
                    # Ignores lines that are too short, titles, and repetitions
                    if (line_clean and 
                        len(line_clean) > 25 and 
                        not line_clean.endswith(':') and
                        line_clean.lower() not in main_text and
                        not line_clean.startswith('#')):
                        additional_info.append(line_clean)
                        if len(additional_info) >= 3:  # Max 3 additional lines
                            break
                if len(additional_info) >= 3:
                    break
            
            if additional_info:
                lines.append("")
                for info in additional_info:
                    lines.append(f"• {info}")
        
        # Sources are not added to the text as they are already displayed as badges in the UI
        answer_text = "\n".join(lines)
        # Cleans multiple empty lines
        answer_text = re.sub(r'\n{3,}', '\n\n', answer_text)
        return self._strip_hashes(answer_text).strip()

    def _post_process_answer(self, answer: str) -> str:
        """
        Post-processing to clean and structure the answer:
        - Removes repetitions
        - Improves structure
        - Cleans formatting
        """
        if not answer:
            return answer

        # Removes multiple empty lines
        lines = [line.strip() for line in answer.split("\n") if line.strip()]
        
        # Adds line breaks
        cleaned = []
        prev_was_heading = False
        
        for i, line in enumerate(lines):
            # Recognizes titles (short lines, often in uppercase or with ":")
            is_heading = (
                len(line) < 60 and 
                (line.endswith(":") or line.isupper() or 
                 (i > 0 and len(lines[i-1]) > 60))
            )
            
            if is_heading and not prev_was_heading and cleaned:
                cleaned.append("")  # Empty line before a title (to avoid duplicate titles)  
            
            cleaned.append(line)
            prev_was_heading = is_heading
        
        return "\n".join(cleaned)

    def _generate_with_ollama(self, question: str, contexts: List[Dict[str, Any]]) -> Optional[str]:
        """
        Generates a natural, structured answer with Ollama from the retrieved chunks.
        Returns None if Ollama is not available or on error.
        """
        if not self.ollama_enabled:
            return None

        # Constructs context from chunks - better structured
        context_parts = []
        for idx, ctx in enumerate(contexts, start=1):
            meta = ctx.get("metadata") or {}
            source = meta.get("source", "unknown source")
            chunk_text = ctx.get("text", "").strip()
            source_name = os.path.basename(source)
            
            # Structured context with clear source
            context_parts.append(
                f"=== Source {idx}: {source_name} ===\n{chunk_text}\n"
            )

        context_text = "\n".join(context_parts)

        # Very structured and precise prompt for RAG
        # IMPORTANT: The context can be in German or English, but the answer should always be in English
        prompt = f"""You are a precise HR assistant who answers questions about company policies based on official documents.

IMPORTANT RULES:
1. Use ONLY the information from the provided context
2. Be precise and factual - no speculation or general statements
3. Structure your answer clearly:
   - Start with a direct, short answer (1-2 sentences)
   - Then details in clear paragraphs
   - Use bullet points when multiple points are relevant
4. If information is missing, say so explicitly
5. No phrases like "according to the documents" or "based on" - be direct
6. No repetitions - each piece of information only once
7. IMPORTANT: Always answer in ENGLISH, even if the context is in German

CONTEXT FROM DOCUMENTS (can be in German or English):
{context_text}

USER QUESTION: {question}

ANSWER (structured, precise, factual, in English):"""

        try:
            response = requests.post(
                f"{self.ollama_base_url}/api/generate",
                json={
                    "model": self.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,  # Lower for more facts, less "blabla"
                        "top_p": 0.8,  # More focused
                        "top_k": 40,  # Less variation
                    }
                },
                timeout=45  # More time for better answers
            )
            response.raise_for_status()
            result = response.json()
            raw_answer = result.get("response", "").strip()
            
            # Post-processing to improve structure
            processed_answer = self._post_process_answer(raw_answer)
            
            return processed_answer
        except requests.exceptions.RequestException as e:
            # On error, it's logged, but simple concatenation continues
            print(f"Ollama not available or error: {e}")
            return None

    def answer(
        self,
        question: str,
        top_k: int = 5,
        policy_doc_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Builds a readable answer + source citations from the chunks.
        Uses Ollama if enabled, otherwise falls back to simple concatenation.
        """
        contexts = self.retrieve(
            question=question,
            top_k=top_k,
            policy_doc_ids=policy_doc_ids,
        )

        if not contexts:
            answer_text = (
                "I couldn't find anything relevant in the documents. "
                "Please try rephrasing your question "
                "or selecting different policies."
            )
            answer_text = self._strip_hashes(answer_text)
            return {
                "answer": answer_text,
                "sources": [],
            }

        # Try first with Ollama, if enabled
        ollama_answer = self._generate_with_ollama(question, contexts)
        
        if ollama_answer:
            # Answer generated by Ollama - more natural and structured format
            answer_text = ollama_answer.strip()
            
            # Sources are not added to the text as they are already displayed as badges in the UI
        else:
            # Fallback: Formatted answer without Ollama (clean and structured)
            answer_text = self._format_fallback_answer(question, contexts)

        answer_text = self._strip_hashes(answer_text)

        # Constructs the list of sources for the return value
        sources: List[Dict[str, Any]] = []
        for idx, ctx in enumerate(contexts, start=1):
            meta = ctx.get("metadata") or {}
            source = meta.get("source", "unknown source")
            chunk_idx = meta.get("chunk_index", "?")
            
            # Extract only the filename (without path)
            clean_source = os.path.basename(str(source)).strip()
            clean_source = self._strip_hashes(clean_source)
            # Remove .md extension for better readability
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
