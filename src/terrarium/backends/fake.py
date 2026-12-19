import hashlib
import json
import math
import random
import time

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

    def _wait(self) -> None:
        """Sleeps for the configured delay."""
        if self.delay:
            time.sleep(self.delay)

    def generate(self, requests: list[Generate]) -> list[str]:
        """Returns a canned conversational line chosen by hashing each request."""
        self._wait()
        return [LINES[_digest("generate", _content(r.messages)) % len(LINES)] for r in requests]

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
