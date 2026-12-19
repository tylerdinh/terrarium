from collections.abc import Callable, Generator
from dataclasses import dataclass, field
from typing import Any, Literal

Message = dict[str, str]
Routine = Generator[Any, Any, Any]


def _add(a: Any, b: Any) -> Any:
    """Adds two optional amounts, keeping None only when both are missing."""
    if a is None and b is None:
        return None
    return (a or 0) + (b or 0)


@dataclass
class Usage:
    tokens_in: int | None = None
    tokens_out: int | None = None
    seconds: float | None = None
    backend: str | None = None

    def plus(self, other: "Usage | None") -> "Usage":
        """Adds another attempt's usage to this one.

        Token counts and seconds add up, treating a missing value as nothing spent; the
        backend is the later one's when it names one.

        Args:
            other: The usage of a later attempt at the same request, or None.

        Returns:
            The combined usage.
        """
        if other is None:
            return self
        return Usage(
            tokens_in=_add(self.tokens_in, other.tokens_in),
            tokens_out=_add(self.tokens_out, other.tokens_out),
            seconds=_add(self.seconds, other.seconds),
            backend=other.backend or self.backend,
        )


@dataclass
class Generate:
    messages: list[Message]
    purpose: str
    max_tokens: int = 200
    parse: Callable[[str], Any] | None = None
    fallback: Any = ""
    seed: int = 0
    kind: Literal["generate"] = "generate"
    owner: str = ""
    usage: Usage | None = None
    json_schema: dict[str, Any] | None = None
    decline: str | None = None

    def interpret(self, raw: str) -> Any:
        """Turns raw model text into this request's value.

        Args:
            raw: The text the backend returned.

        Returns:
            The parsed value, or the stripped text when there is no parser.

        Raises:
            ValueError: If the parser rejects the text.
        """
        text = raw.strip()
        if self.parse is None:
            if not text:
                raise ValueError("empty reply")
            return text
        return self.parse(text)


@dataclass
class Choose:
    messages: list[Message]
    options: list[str]
    purpose: str
    fallback: int = 0
    seed: int = 0
    kind: Literal["choose"] = "choose"
    owner: str = ""
    usage: Usage | None = None

    def interpret(self, raw: int) -> str:
        """Turns the backend's option index into the chosen option.

        Args:
            raw: The index the backend returned.

        Returns:
            The chosen option.

        Raises:
            ValueError: If the index is not one of the options.
        """
        if not isinstance(raw, int) or not 0 <= raw < len(self.options):
            raise ValueError(f"option index {raw!r} out of range")
        return self.options[raw]

    def fallback_value(self) -> str:
        """Returns the option used when the model never gives a valid answer."""
        return self.options[self.fallback]


@dataclass
class Score:
    messages: list[Message]
    low: int
    high: int
    purpose: str
    fallback: float = 0.0
    seed: int = 0
    kind: Literal["score"] = "score"
    owner: str = ""
    usage: Usage | None = None

    def interpret(self, raw: float) -> float:
        """Checks that a score lies in [0, 1].

        Args:
            raw: The score the backend returned.

        Returns:
            The score.

        Raises:
            ValueError: If the score is outside [0, 1].
        """
        value = float(raw)
        if not 0.0 <= value <= 1.0:
            raise ValueError(f"score {value} outside [0, 1]")
        return value


@dataclass
class Embed:
    text: str
    purpose: str
    seed: int = 0
    fallback: list[float] = field(default_factory=list)
    kind: Literal["embed"] = "embed"
    owner: str = ""
    usage: Usage | None = None

    def interpret(self, raw: list[float]) -> list[float]:
        """Checks that an embedding is a non-empty vector.

        Args:
            raw: The vector the backend returned.

        Returns:
            The vector as a list of floats.

        Raises:
            ValueError: If the vector is empty.
        """
        if not raw:
            raise ValueError("empty embedding")
        return [float(x) for x in raw]


Request = Generate | Choose | Score | Embed


def fallback_of(request: Request) -> Any:
    """Returns the value a request resolves to when every attempt fails."""
    if isinstance(request, Choose):
        return request.fallback_value()
    return request.fallback


def ask(request: Request) -> Routine:
    """Issues one model request from inside a routine and returns its value.

    Use it as `value = yield from ask(request)`.

    Args:
        request: The request to send.

    Returns:
        The request's interpreted value, or its fallback.
    """
    return (yield request)


def ask_all(requests: list[Request]) -> Routine:
    """Issues several model requests at once from inside a routine.

    Use it as `values = yield from ask_all(requests)`.

    Args:
        requests: The requests to send together.

    Returns:
        Their values, in the same order.
    """
    if not requests:
        return []
    return (yield list(requests))
