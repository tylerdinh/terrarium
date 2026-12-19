import math
import re
from dataclasses import dataclass, field
from typing import Any, Literal

from terrarium.entity import ActionSpec, Component
from terrarium.events import MemoryWritten
from terrarium.requests import Embed, Generate, Routine, Score, ask, ask_all

RULE_IMPORTANCE = {"observation": 2.0, "conversation": 5.0, "reflection": 7.0, "plan": 5.0}
CITATION = re.compile(r"\(\s*because of\s*([0-9,\s]+)\)", re.IGNORECASE)


@dataclass
class MemoryRecord:
    id: int
    kind: str
    text: str
    created: int
    last_access: int
    importance: float
    embedding: list[float] | None = None
    evidence: list[int] = field(default_factory=list)


@dataclass
class Weights:
    recency: float = 1.0
    importance: float = 1.0
    relevance: float = 1.0
    decay: float = 0.99


def cosine(a: list[float], b: list[float]) -> float:
    """Returns the cosine similarity of two vectors, or 0 when either is empty or zero."""
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def normalize(values: list[float]) -> list[float]:
    """Min-max scales values to [0, 1]; equal values all become 1."""
    if not values:
        return []
    low, high = min(values), max(values)
    if high == low:
        return [1.0] * len(values)
    return [(value - low) / (high - low) for value in values]


def retrieve(
    records: list[MemoryRecord],
    query: list[float] | None,
    now: int,
    weights: Weights,
    limit: int,
) -> list[tuple[float, MemoryRecord]]:
    """Ranks memories by weighted recency, importance and relevance.

    Recency decays with simulated time since a memory was last accessed:
    decay ** (now - last_access). Each of the three scores is min-max normalized
    across the candidates before weighting, so the weights are comparable.
    Relevance is the cosine similarity to the query and counts as 0 without a query.

    Args:
        records: The candidate memories.
        query: The query's embedding, or None.
        now: The current timestep.
        weights: The weights and the recency decay rate.
        limit: How many memories to return.

    Returns:
        Up to limit (score, memory) pairs, best first; ties go to the newer memory.
    """
    if not records:
        return []
    recency = normalize([weights.decay ** max(now - record.last_access, 0) for record in records])
    importance = normalize([record.importance for record in records])
    if query is None:
        relevance = [0.0] * len(records)
    else:
        relevance = normalize([cosine(query, record.embedding or []) for record in records])
    scored = [
        (weights.recency * rec + weights.importance * imp + weights.relevance * rel, record)
        for rec, imp, rel, record in zip(recency, importance, relevance, records)
    ]
    scored.sort(key=lambda pair: (-pair[0], -pair[1].id))
    return scored[:limit]


class EmbeddingCache:

    def __init__(self):
        """Creates a cache of text embeddings, meant to be shared by every entity in a run.

        Register it in the World's shared objects so snapshots include it.
        """
        self.vectors: dict[str, list[float]] = {}

    def get_state(self) -> dict[str, Any]:
        """Returns the cached vectors."""
        return {"vectors": self.vectors}

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores cached vectors."""
        self.vectors = {text: list(vector) for text, vector in state["vectors"].items()}

    def embed_all(self, texts: list[str], purpose: str = "embed") -> Routine:
        """Returns embeddings for texts, asking the model only for texts not seen before.

        Args:
            texts: The texts to embed.
            purpose: The purpose recorded on model calls.

        Returns:
            A routine that returns one vector per text.
        """
        missing = list(dict.fromkeys(text for text in texts if text not in self.vectors))
        vectors = yield from ask_all([Embed(text, purpose) for text in missing])
        for text, vector in zip(missing, vectors):
            if vector:
                self.vectors[text] = vector
        return [self.vectors.get(text, []) for text in texts]


class MemoryStream(Component):
    label = "What you remember"

    def __init__(
        self,
        cache: EmbeddingCache | None = None,
        importance: Literal["rule", "model"] = "rule",
        weights: Weights | None = None,
        limit: int = 6,
        relevance: bool = True,
    ):
        """Creates a memory of typed records with scored retrieval.

        New memories are committed at the end of the step. Importance is scored once,
        when a memory is written, either by a fixed rule per kind or by the model.

        Args:
            cache: Shared embedding cache; a private one is created when omitted.
            importance: "rule" for fixed scores per kind, or "model" to ask the model.
            weights: Retrieval weights and recency decay.
            limit: How many memories to show before each decision.
            relevance: Whether to embed memories and queries for relevance.
        """
        self.cache = cache or EmbeddingCache()
        self.importance = importance
        self.weights = weights or Weights()
        self.limit = limit
        self.relevance = relevance
        self.records: list[MemoryRecord] = []
        self._pending: list[tuple[str, str, list[int]]] = []
        self.now = 0

    def observe(self, observation: str, kind: str = "observation") -> None:
        """Buffers an observation to be written as a memory at the end of the step."""
        self._pending.append((kind, observation, []))

    def remember(self, kind: str, text: str, evidence: list[int] | None = None) -> None:
        """Buffers a memory written by another component, such as a reflection."""
        self._pending.append((kind, text, list(evidence or [])))

    def update(self) -> Routine:
        """Writes buffered memories stamped with the current step, then moves the memory's clock past it.

        A step can commit several times when it has committing phases; every commit in a
        step stamps memories with the same step.
        """
        step = self.entity.log.t if self.entity.log is not None else self.now
        written = yield from self.write(step)
        self.now = step + 1
        return written

    def write(self, at: int) -> Routine:
        """Writes buffered memories, scoring importance and embedding them in batches.

        Args:
            at: The timestep the memories are stamped with.

        Returns:
            A routine that returns the new memories.
        """
        pending, self._pending = self._pending, []
        if not pending:
            return []
        texts = [text for _, text, _ in pending]
        if self.importance == "model":
            scores = yield from ask_all([
                Score(
                    [
                        {"role": "system", "content": f"You are {self.entity.name}."},
                        {
                            "role": "user",
                            "content": "On a scale of 1 (mundane) to 9 (life-changing), how important is this memory to you? "
                            f"Answer with one digit.\nMemory: {text}",
                        },
                    ],
                    1,
                    9,
                    "importance",
                    fallback=0.5,
                )
                for text in texts
            ])
            importances = [1.0 + 8.0 * score for score in scores]
        else:
            importances = [RULE_IMPORTANCE.get(kind, 3.0) for kind, _, _ in pending]
        vectors = (yield from self.cache.embed_all(texts, "embed:memory")) if self.relevance else [None] * len(texts)
        written = []
        for (kind, text, evidence), importance, vector in zip(pending, importances, vectors):
            record = MemoryRecord(len(self.records), kind, text, at, at, round(importance, 3), vector or None, evidence)
            self.records.append(record)
            written.append(record)
            self.entity.record(
                MemoryWritten,
                memory_id=record.id,
                kind=kind,
                text=text,
                importance=record.importance,
                evidence=evidence,
            )
        return written

    def recall(self, query: str | None, limit: int | None = None) -> Routine:
        """Retrieves the best memories for a query and marks them as accessed.

        Args:
            query: Text to compare memories with, or None to rank by recency and importance only.
            limit: How many memories to return; defaults to the component's limit.

        Returns:
            A routine that returns the memories, best first.
        """
        vector = None
        if query and self.relevance and self.records:
            vector = (yield from self.cache.embed_all([query], "embed:query"))[0] or None
        ranked = retrieve(self.records, vector, self.now, self.weights, limit or self.limit)
        for _, record in ranked:
            record.last_access = self.now
        return [record for _, record in ranked]

    def pre_act(self, spec: ActionSpec) -> Routine:
        """Shows the memories most relevant to the decision, oldest first."""
        query = "\n".join(part for part in (spec.situation, spec.call_to_action) if part)
        memories = yield from self.recall(query)
        if not memories:
            return "Nothing yet."
        return "\n".join(f"- {record.text}" for record in sorted(memories, key=lambda record: record.id))

    def get_state(self) -> dict[str, Any]:
        """Returns all memories and buffered observations."""
        return {
            "records": [record.__dict__ for record in self.records],
            "pending": [list(item) for item in self._pending],
            "now": self.now,
        }

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores memories and buffered observations."""
        self.records = [MemoryRecord(**record) for record in state.get("records", [])]
        self._pending = [(kind, text, list(evidence)) for kind, text, evidence in state.get("pending", [])]
        self.now = state.get("now", 0)


def parse_questions(text: str, count: int) -> list[str]:
    """Reads up to count questions from a model reply, one per line, dropping numbering."""
    questions = []
    for line in text.splitlines():
        cleaned = re.sub(r"^\s*(?:[-*]|\d+[.)])\s*", "", line).strip()
        if cleaned:
            questions.append(cleaned)
    return questions[:count]


def parse_insights(text: str, numbered: list[MemoryRecord]) -> list[tuple[str, list[int]]]:
    """Reads insights in the form `insight (because of 1, 3)` and maps the numbers to memory ids.

    An insight without a usable citation is linked to every memory it was shown, so
    every reflection keeps its evidence.

    Args:
        text: The model's reply.
        numbered: The memories shown to the model, numbered from 1 in this order.

    Returns:
        Pairs of insight text and evidence memory ids.
    """
    insights = []
    for line in text.splitlines():
        line = re.sub(r"^\s*(?:[-*]|\d+[.)])\s*", "", line).strip()
        if not line:
            continue
        match = CITATION.search(line)
        evidence = []
        if match:
            for part in match.group(1).split(","):
                part = part.strip()
                if part.isdigit() and 1 <= int(part) <= len(numbered):
                    evidence.append(numbered[int(part) - 1].id)
            line = (line[:match.start()] + line[match.end():]).strip()
        insights.append((line, evidence or [record.id for record in numbered]))
    return insights


class Reflection(Component):

    def __init__(self, threshold: float = 30.0, questions: int = 2, per_question: int = 2, recent: int = 20):
        """Creates the component that turns accumulated experience into higher-level insights.

        Reflection runs at the end of a step once the importance of memories written since
        the last reflection reaches the threshold. It asks for focal questions about recent
        memories, retrieves memories for each question, and writes insights that cite them.
        It must come after the MemoryStream in the entity's components.

        Args:
            threshold: Accumulated importance that triggers a reflection.
            questions: How many focal questions to ask.
            per_question: How many insights to write per question.
            recent: How many recent memories the questions are based on.
        """
        self.threshold = threshold
        self.questions = questions
        self.per_question = per_question
        self.recent = recent
        self.seen = 0
        self.accumulated = 0.0

    def update(self) -> Routine:
        """Reflects when enough importance has accumulated since the last reflection."""
        stream = self.entity.component(MemoryStream)
        fresh = [record for record in stream.records[self.seen:] if record.kind != "reflection"]
        self.seen = len(stream.records)
        self.accumulated += sum(record.importance for record in fresh)
        if self.accumulated < self.threshold:
            return None
        self.accumulated = 0.0
        recent = stream.records[-self.recent:]
        statements = "\n".join(f"- {record.text}" for record in recent)
        reply = yield from ask(
            Generate(
                [
                    {"role": "system", "content": f"You are {self.entity.name}, thinking back on recent days."},
                    {
                        "role": "user",
                        "content": f"{statements}\n\nGiven only the statements above, what are the {self.questions} most salient "
                        "high-level questions you could answer about yourself and the people around you? One question per line.",
                    },
                ],
                "reflect:questions",
                max_tokens=120,
            )
        )
        questions = parse_questions(reply, self.questions) or ["What have I learned recently?"]
        found = []
        for question in questions:
            found.append((yield from stream.recall(question, 8)))
        prompts = []
        for memories in found:
            listing = "\n".join(f"{number}. {record.text}" for number, record in enumerate(memories, start=1))
            prompts.append(
                Generate(
                    [
                        {"role": "system", "content": f"You are {self.entity.name}, thinking back on recent days."},
                        {
                            "role": "user",
                            "content": f"Statements:\n{listing}\n\nWhat {self.per_question} high-level insights can you infer from the "
                            "statements above? One per line, in the form: insight (because of 1, 3)",
                        },
                    ],
                    "reflect:insights",
                    max_tokens=200,
                )
            )
        replies = yield from ask_all(prompts)
        for memories, text in zip(found, replies):
            for insight, evidence in parse_insights(text, memories)[: self.per_question]:
                stream.remember("reflection", insight, evidence)
        yield from stream.write(stream.now - 1)
        self.seen = len(stream.records)
        return None

    def get_state(self) -> dict[str, Any]:
        """Returns how much importance has accumulated toward the next reflection."""
        return {"seen": self.seen, "accumulated": self.accumulated}

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores the progress toward the next reflection."""
        self.seen = state.get("seen", 0)
        self.accumulated = state.get("accumulated", 0.0)
