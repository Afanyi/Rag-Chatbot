import os
os.environ["ANONYMIZED_TELEMETRY"] = "false"

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Optional, Tuple

import numpy as np
import requests
from sentence_transformers import SentenceTransformer

from config import Config


BASE_DIR = Path(__file__).resolve().parent
INTENTS_MD_PATH = (BASE_DIR / Config.DATA_PATH / "hr_policies/question_intents.md").resolve()


@dataclass
class IntentDefinition:
    intent_id: str
    description: str = ""
    example_questions: List[str] = field(default_factory=list)
    canonical_question: Optional[str] = None
    policy_docs: Optional[List[str]] = None
    canonical_answer: Optional[str] = None  # optional, not used yet


class IntentMatcher:
    """
    Matches user questions to predefined intents based on semantic similarity
    of example questions stored in question_intents.md.

    2-stage logic:
    1) Fast embedding similarity (SentenceTransformer)
    2) Optional LLM refinement with Ollama for borderline cases
       (so paraphrases with lower raw similarity can still hit the same intent).

    If the markdown file is missing or empty, the matcher is effectively disabled
    and match_intent(...) always returns (None, 0.0).
    """

    def __init__(
        self,
        embedding_model: SentenceTransformer,
        intents_md_path: Optional[Path] = None,
        min_similarity: float = 0.6,
        high_similarity: float = 0.72,
        llm_min_similarity: float = 0.40,
        llm_top_k: int = 4,
        use_ollama: bool = True,
    ) -> None:
        """
        :param embedding_model: sentence-transformers model used by your RAGEngine
        :param intents_md_path: path to question_intents.md (defaults to data/question_intents.md)
        :param min_similarity: minimal cosine similarity to accept purely by embeddings
        :param high_similarity: similarity above which we confidently accept without LLM
        :param llm_min_similarity: minimal similarity before we even bother asking Ollama
        :param llm_top_k: how many best intent candidates to show Ollama
        :param use_ollama: whether to use Ollama as second-stage classifier
        """
        self.embedding_model = embedding_model
        self.intents_md_path = intents_md_path or INTENTS_MD_PATH

        # Embedding thresholds
        self.min_similarity = float(min_similarity)
        self.high_similarity = float(high_similarity)
        self.llm_min_similarity = float(llm_min_similarity)
        self.llm_top_k = int(llm_top_k)

        # Ollama settings
        self.use_ollama = use_ollama and Config.OLLAMA_ENABLED
        self.ollama_base_url = Config.OLLAMA_BASE_URL
        self.ollama_model = Config.OLLAMA_MODEL

        # intent_id -> IntentDefinition
        self._intents: Dict[str, IntentDefinition] = {}
        # Flattened list of all example questions
        self._example_questions: List[str] = []
        # For each example question, the owning intent_id
        self._example_intent_ids: List[str] = []
        # Embeddings (normalized) of all example questions
        self._example_embeddings: Optional[np.ndarray] = None

        # Flag to quickly check if matcher is usable
        self.is_enabled: bool = False

        self._load()

    # === Loading & parsing ===

    def _load(self) -> None:
        """
        Loads intents from the markdown file and prepares embeddings.
        """
        if not self.intents_md_path.exists():
            print(f"[IntentMatcher] Intent file not found: {self.intents_md_path}")
            return

        try:
            text = self.intents_md_path.read_text(encoding="utf-8")
        except Exception as exc:
            print(f"[IntentMatcher] Failed to read intent file: {exc}")
            return

        intents = self._parse_markdown(text)
        if not intents:
            print("[IntentMatcher] No intents parsed from markdown.")
            return

        # Set canonical_question and attach policy docs by prefix
        for intent_id, definition in intents.items():
            if not definition.example_questions:
                continue
            if not definition.canonical_question:
                definition.canonical_question = definition.example_questions[0]

        self._assign_policy_docs(intents)

        # Build flattened lists
        example_questions: List[str] = []
        example_intent_ids: List[str] = []
        for intent_id, definition in intents.items():
            for q in definition.example_questions:
                q_clean = q.strip()
                if not q_clean:
                    continue
                example_questions.append(q_clean)
                example_intent_ids.append(intent_id)

        if not example_questions:
            print("[IntentMatcher] No example questions available for intents.")
            return

        # Compute embeddings (normalized for cosine similarity)
        try:
            embeddings = self.embedding_model.encode(
                example_questions,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
        except TypeError:
            # Older sentence-transformers versions may not support normalize_embeddings
            raw = self.embedding_model.encode(example_questions, show_progress_bar=False)
            raw = np.asarray(raw)
            norms = np.linalg.norm(raw, axis=1, keepdims=True) + 1e-12
            embeddings = raw / norms

        self._intents = intents
        self._example_questions = example_questions
        self._example_intent_ids = example_intent_ids
        self._example_embeddings = np.asarray(embeddings, dtype=float)
        self.is_enabled = True

        print(
            f"[IntentMatcher] Loaded {len(self._intents)} intents "
            f"with {len(self._example_questions)} example questions "
            f"from {self.intents_md_path}"
        )

    @staticmethod
    def _parse_markdown(text: str) -> Dict[str, IntentDefinition]:
        """
        Very small parser for the question_intents.md structure.

        Expected structure:

        ## Intent: some.intent.id

        Optional description line (not starting with '-').
        Then multiple bullet lines:

        - Example question 1
        - Example question 2
        ...
        """
        intents: Dict[str, IntentDefinition] = {}

        lines = text.splitlines()
        current: Optional[IntentDefinition] = None
        reading_examples = False

        for raw_line in lines:
            line = raw_line.rstrip("\n")
            stripped = line.strip()

            if stripped.startswith("## Intent:"):
                # Flush previous
                if current is not None and current.intent_id:
                    intents[current.intent_id] = current

                intent_id = stripped.split("Intent:", 1)[1].strip()
                current = IntentDefinition(intent_id=intent_id)
                reading_examples = False
                continue

            if current is None:
                continue

            if not stripped:
                # blank line – ignore
                continue

            if stripped.startswith("---") and current.intent_id and current.intent_id not in intents:
                # delimiter lines '---' between sections → ignore
                continue

            if stripped.startswith("- "):
                question = stripped[2:].strip()
                if question:
                    current.example_questions.append(question)
                    reading_examples = True
                continue

            # Non-bullet line and not a heading: treat the first such line as description
            if not reading_examples and not current.description:
                current.description = stripped
                continue

            # Any other non-empty line after description and before bullets is ignored

        # Flush last intent
        if current is not None and current.intent_id:
            intents[current.intent_id] = current

        return intents

    @staticmethod
    def _assign_policy_docs(intents: Dict[str, IntentDefinition]) -> None:
        """
        Attach policy_docs list based on intent_id prefix.

        This keeps the mapping maintainable even if you add new intents later.
        """
        for intent_id, definition in intents.items():
            # Skip if explicitly set in future
            if definition.policy_docs:
                continue

            if intent_id.startswith("working_hours."):
                definition.policy_docs = ["working_hours_policy.md"]
            elif intent_id.startswith("vacation."):
                definition.policy_docs = ["gitlab_vacation_policy.md"]
            elif intent_id.startswith("remote_work."):
                definition.policy_docs = ["remote_work_policy.md", "gitlab_vacation_policy.md"]
            elif intent_id.startswith("travel_expenses."):
                definition.policy_docs = ["travel_expense_policy.md"]
            elif intent_id.startswith("performance_review."):
                definition.policy_docs = ["performance_review_policy.md"]
            elif intent_id.startswith("employee."):
                definition.policy_docs = ["employee_rights_and_obligations.md"]
            elif intent_id.startswith("data_protection."):
                definition.policy_docs = ["data_protection_and_it_security.md"]
            elif intent_id.startswith("career."):
                definition.policy_docs = [
                    "internal_mobility_and_training.md",
                    "roles_and_career_levels.md",
                ]
            elif intent_id.startswith("misconduct."):
                definition.policy_docs = ["misconduct_and_disciplinary_process.md"]
            elif intent_id.startswith("leadership."):
                definition.policy_docs = ["leadership_and_feedback_policy.md"]
            elif intent_id.startswith("celebrations."):
                definition.policy_docs = ["celebrations.md"]
            elif intent_id.startswith("company."):
                definition.policy_docs = ["company_overview.md"]
            # else: leave None → RAG will use global policy selection

    # === Ollama helper ===

    def _classify_with_ollama(
        self,
        question: str,
        candidates: List[IntentDefinition],
    ) -> Optional[str]:
        """
        Second-stage classifier:
        Asks Ollama which candidate intent best matches the user's question.

        Returns an intent_id from candidates, or None if Ollama says "NONE" or is unsure.
        """
        if not self.use_ollama or not candidates:
            print("not used")
            return None

        # Build a compact prompt with candidate intents
        parts = [
            "You are an assistant that matches a user question to the BEST fitting intent.",
            "Each intent has an ID, a canonical question and a short description.",
            "",
            "USER QUESTION:",
            question.strip(),
            "",
            "CANDIDATE INTENTS:",
        ]

        for idx, cand in enumerate(candidates, start=1):
            parts.append(f"{idx}. ID: {cand.intent_id}")
            if cand.canonical_question:
                parts.append(f"   Canonical question: {cand.canonical_question}")
            if cand.description:
                parts.append(f"   Description: {cand.description}")
            parts.append("")

        parts.append(
            "INSTRUCTIONS:\n"
            "- Choose the single most appropriate intent ID from the list above.\n"
            "- If NONE of the intents really fit, answer with: NONE\n"
            "- ANSWER FORMAT: Only one token: either an intent ID (exactly as listed) or NONE."
        )

        prompt = "\n".join(parts)

        try:
            response = requests.post(
                f"{self.ollama_base_url}/api/generate",
                json={
                    "model": self.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.0,  # deterministic classification
                        "top_p": 0.9,
                        "top_k": 40,
                    },
                },
                timeout=25,
            )
            response.raise_for_status()
            data = response.json()
            raw = (data.get("response") or "").strip()
            if not raw:
                return None

            # We requested ONE token, but be robust: take first word of first line
            first_line = raw.splitlines()[0].strip()
            token = first_line.split()[0].strip().strip('"').strip("'").strip(",")

            if token.upper() == "NONE":
                return None

            # Direct ID match
            candidate_ids = {c.intent_id for c in candidates}
            if token in candidate_ids:
                return token

            # Fallback: check if any candidate id appears in response text
            for cid in candidate_ids:
                if cid in raw:
                    return cid

            return None
        except requests.RequestException as exc:
            print(f"[IntentMatcher] Ollama classification error: {exc}")
            return None

    # === Public API ===

    def match_intent(self, question: str) -> Tuple[Optional[IntentDefinition], float]:
        """
        Returns (IntentDefinition, similarity_score) if a matching intent is found,
        otherwise (None, best_similarity_score_seen).

        Logic:
        1) If no intents loaded → (None, 0.0)
        2) Compute embedding similarity for all example questions
        3) If best_score >= high_similarity → accept directly
        4) Else if best_score >= min_similarity → accept directly
        5) Else if best_score >= llm_min_similarity → ask Ollama among top-k candidate intents
        """
        question = (question or "").strip()
        if not self.is_enabled or not question or self._example_embeddings is None:
            return None, 0.0

        # Encode user question
        try:
            q_emb = self.embedding_model.encode(
                [question],
                normalize_embeddings=True,
                show_progress_bar=False,
            )[0]
        except TypeError:
            raw = self.embedding_model.encode([question], show_progress_bar=False)[0]
            raw = np.asarray(raw, dtype=float)
            norm = np.linalg.norm(raw) + 1e-12
            q_emb = raw / norm

        q_emb = np.asarray(q_emb, dtype=float)

        # Cosine similarity because embeddings are normalized
        scores = self._example_embeddings @ q_emb
        best_idx = int(np.argmax(scores))
        best_score = float(scores[best_idx])

        if best_score < self.llm_min_similarity:
            # Too far away even for LLM refinement
            return None, best_score

        best_intent_id = self._example_intent_ids[best_idx]
        best_intent = self._intents.get(best_intent_id)

        # 1) High confidence purely from embeddings
        if best_score >= self.high_similarity:
            return best_intent, best_score

        # 2) Moderate confidence purely from embeddings
        if best_score >= self.min_similarity:
            return best_intent, best_score

        # 3) Use Ollama refinement for borderline cases
        if self.use_ollama:
            # Take top-k example indices ordered by similarity
            sorted_indices = np.argsort(scores)[::-1]  # descending
            top_indices = sorted_indices[: min(self.llm_top_k, len(sorted_indices))]

            # Build a unique list of candidate intents (no duplicates)
            candidate_ids: List[str] = []
            for idx in top_indices:
                iid = self._example_intent_ids[int(idx)]
                if iid not in candidate_ids:
                    candidate_ids.append(iid)

            candidates: List[IntentDefinition] = [
                self._intents[iid] for iid in candidate_ids if iid in self._intents
            ]

            chosen_id = self._classify_with_ollama(question, candidates)
            if chosen_id:
                chosen_intent = self._intents.get(chosen_id)
                if chosen_intent:
                    # We keep best_score as an approximate quality indicator
                    return chosen_intent, best_score

        # No confident match
        return None, best_score
