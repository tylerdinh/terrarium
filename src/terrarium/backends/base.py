from typing import Protocol

from terrarium.requests import Choose, Embed, Generate, Score


class Backend(Protocol):
    name: str

    def generate(self, requests: list[Generate]) -> list[str]:
        """Generates one reply per request, in order.

        Every method receives requests whose `seed` and `owner` (the key of the routine
        that asked, usually an entity id) the scheduler has already set. A backend may
        report what answering a request cost by setting `request.usage` to a `Usage`
        with its input and output token counts, the seconds it took and, for backends
        that delegate, the name of the backend that answered. The scheduler clears
        `usage` before each call and logs it, summed over attempts, on the request's
        model_call event. Backends that leave it unset are logged with no usage.
        """
        ...

    def choose(self, requests: list[Choose]) -> list[int]:
        """Picks one option index per request, in order; may set `request.usage` like generate."""
        ...

    def score(self, requests: list[Score]) -> list[float]:
        """Scores each request in [0, 1], in order; may set `request.usage` like generate."""
        ...

    def embed(self, requests: list[Embed]) -> list[list[float]]:
        """Embeds each request's text, in order; may set `request.usage` like generate."""
        ...
