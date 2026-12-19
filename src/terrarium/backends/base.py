from typing import Any, Protocol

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

        A generate request may also carry hints about the reply it expects, which a
        backend can use or ignore: `json_schema`, a JSON Schema the reply must match as a
        JSON object, and `decline`, the reply that means the speaker has nothing to say,
        such as "PASS". The prompt already asks for both, so models that can't be
        constrained still see them.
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


def describe_backend(backend: Any) -> dict[str, Any]:
    """Returns what a run log records about a backend: its name and the settings that shape its answers.

    Backends describe themselves with a `describe()` method; one without it is recorded by
    name only. Secrets such as API keys are never included.

    Args:
        backend: The backend.

    Returns:
        A JSON-ready description.
    """
    describe = getattr(backend, "describe", None)
    return describe() if callable(describe) else {"name": backend.name}
