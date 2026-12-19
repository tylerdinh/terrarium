import hashlib
import json
import math
import random
import time

from typing import Any

from terrarium.requests import Choose, Embed, Generate, Message, Score

LINES = [
    "I've been thinking about that a lot lately.",
    "Honestly, I'm not sure I agree with you there.",
    "That's a fair point, I hadn't looked at it that way.",
    "I heard something different from a neighbor yesterday.",
    "Let's see how things look in a few days.",
    "I trust what I've seen with my own eyes more than rumors.",
    "You might be right, but I want to hear more first.",
    "Everyone around here seems to have an opinion on it.",
    "I think we should keep an open mind.",
    "That's exactly what I was worried about.",
    "I can see why people feel strongly about this.",
    "Maybe we can talk about it again tomorrow.",
    "I'm changing my mind the more I hear.",
    "It's hard to know who to believe these days.",
    "I'd rather focus on what we can actually do.",
    "That reminds me of something that happened last spring.",
]


def _digest(*parts: object) -> int:
    """Hashes JSON-encoded parts into a large integer."""
    payload = json.dumps(parts, sort_keys=True, ensure_ascii=False)
    return int.from_bytes(hashlib.sha256(payload.encode()).digest()[:8], "big")


def _content(messages: list[Message]) -> list[list[str]]:
    """Reduces chat messages to their role and content."""
    return [[message.get("role", ""), message.get("content", "")] for message in messages]


def _example(schema: dict[str, Any], defs: dict[str, Any], rng: random.Random) -> Any:
    """Builds a value that matches a JSON Schema, preferring the schema's own examples and enums.

    Args:
        schema: The schema, or a part of one.
        defs: The schema's `$defs`, for resolving references.
        rng: The random stream that picks values.

    Returns:
        A JSON-compatible value.
    """
    if "$ref" in schema:
        return _example(defs.get(schema["$ref"].rsplit("/", 1)[-1], {}), defs, rng)
    if schema.get("examples"):
        return rng.choice(schema["examples"])
    if schema.get("enum"):
        return rng.choice(schema["enum"])
    if "const" in schema:
        return schema["const"]
    for key in ("anyOf", "oneOf"):
        if schema.get(key):
            options = [option for option in schema[key] if option.get("type") != "null"] or schema[key]
            return _example(rng.choice(options), defs, rng)
    kind = schema.get("type")
    if kind == "object":
        required = set(schema.get("required", []))
        return {
            name: _example(part, defs, rng)
            for name, part in schema.get("properties", {}).items()
            if name in required or rng.random() < 0.5
        }
    if kind == "array":
        low = schema.get("minItems", 1)
        count = rng.randint(low, max(low, min(schema.get("maxItems", 3), 3)))
        return [_example(schema.get("items", {}), defs, rng) for _ in range(count)]
    if kind == "integer":
        low = schema.get("minimum", schema.get("exclusiveMinimum", -1) + 1)
        return rng.randint(low, schema.get("maximum", low + 9))
    if kind == "number":
        low = schema.get("minimum", 0.0)
        return round(rng.uniform(low, schema.get("maximum", low + 10.0)), 2)
    if kind == "boolean":
        return rng.random() < 0.5
    if kind == "null":
        return None
    return rng.choice(LINES)[: schema.get("maxLength", 200)]


class FakeBackend:
    name = "fake"

    def __init__(self, dimensions: int = 16, delay: float = 0.0):
        """Creates a deterministic backend whose answers depend only on request content.

        Because each answer is a pure function of its request, batching, call order
        and concurrency can never change a run's results.

        Args:
            dimensions: Length of the embedding vectors it returns.
            delay: Seconds to wait per call, to imitate a slow model when trying live viewing.
        """
        self.dimensions = dimensions
        self.delay = delay

    def describe(self) -> dict[str, Any]:
        """Returns the backend's name and embedding size for the run log."""
        return {"name": self.name, "dimensions": self.dimensions}

    def _wait(self) -> None:
        """Sleeps for the configured delay."""
        if self.delay:
            time.sleep(self.delay)

    def generate(self, requests: list[Generate]) -> list[str]:
        """Returns a canned reply chosen by hashing each request.

        Most requests get a conversational line. A request that names a decline word gets
        it about two times in five. A request with a JSON schema usually gets a matching
        JSON object, built from the schema's examples where it has them, and otherwise a
        line of prose or an empty object, so callers meet invalid replies too.
        """
        self._wait()
        return [self._reply(request) for request in requests]

    def _reply(self, request: Generate) -> str:
        """Returns the canned reply to one generate request."""
        digest = _digest("generate", _content(request.messages))
        if request.decline is not None and _digest("decline", _content(request.messages)) % 5 < 2:
            return request.decline
        if request.json_schema is None:
            return LINES[digest % len(LINES)]
        if digest % 8 == 0:
            return LINES[digest % len(LINES)]
        if digest % 8 == 1:
            return "{}"
        schema = request.json_schema
        return json.dumps(_example(schema, schema.get("$defs", {}), random.Random(digest)))

    def choose(self, requests: list[Choose]) -> list[int]:
        """Returns an option index chosen by hashing each request and its options."""
        self._wait()
        return [_digest("choose", _content(r.messages), r.options) % len(r.options) for r in requests]

    def score(self, requests: list[Score]) -> list[float]:
        """Returns a score in [0, 1] derived from a hash of each request."""
        return [(_digest("score", _content(r.messages), r.low, r.high) % 1001) / 1000 for r in requests]

    def embed(self, requests: list[Embed]) -> list[list[float]]:
        """Returns a unit vector seeded by a hash of each request's text."""
        vectors = []
        for request in requests:
            rng = random.Random(_digest("embed", request.text))
            vector = [rng.gauss(0.0, 1.0) for _ in range(self.dimensions)]
            norm = math.sqrt(sum(x * x for x in vector)) or 1.0
            vectors.append([round(x / norm, 6) for x in vector])
        return vectors
