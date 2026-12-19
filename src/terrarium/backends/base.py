from typing import Protocol

from terrarium.requests import Choose, Embed, Generate, Score


class Backend(Protocol):
    name: str

    def generate(self, requests: list[Generate]) -> list[str]:
        """Generates one reply per request, in order."""
        ...

    def choose(self, requests: list[Choose]) -> list[int]:
        """Picks one option index per request, in order."""
        ...

    def score(self, requests: list[Score]) -> list[float]:
        """Scores each request in [0, 1], in order."""
        ...

    def embed(self, requests: list[Embed]) -> list[list[float]]:
        """Embeds each request's text, in order."""
        ...
