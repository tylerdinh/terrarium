import time
from collections import defaultdict
from collections.abc import Callable
from typing import Any

from terrarium.backends.base import Backend, describe_backend
from terrarium.requests import Choose, Embed, Generate, Score

KINDS = ("generate", "choose", "score", "embed")


class BudgetExceeded(RuntimeError):
    pass


class Wrapper:

    def __init__(self, inner: Backend):
        """Wraps a backend so calls can be observed or limited.

        Args:
            inner: The backend that does the work.
        """
        self.inner = inner
        self.name = inner.name

    def describe(self) -> dict[str, Any]:
        """Returns the wrapped backend's description."""
        return describe_backend(self.inner)

    def call(self, kind: str, requests: list[Any], method: Callable[[list[Any]], list[Any]]) -> list[Any]:
        """Runs one backend call; subclasses add behavior around it."""
        return method(requests)

    def generate(self, requests: list[Generate]) -> list[str]:
        """Generates replies through the wrapped backend."""
        return self.call("generate", requests, self.inner.generate)

    def choose(self, requests: list[Choose]) -> list[int]:
        """Chooses options through the wrapped backend."""
        return self.call("choose", requests, self.inner.choose)

    def score(self, requests: list[Score]) -> list[float]:
        """Scores requests through the wrapped backend."""
        return self.call("score", requests, self.inner.score)

    def embed(self, requests: list[Embed]) -> list[list[float]]:
        """Embeds texts through the wrapped backend."""
        return self.call("embed", requests, self.inner.embed)


class Retrying(Wrapper):

    def __init__(self, inner: Backend, attempts: int = 3, delay: float = 1.0):
        """Retries backend calls that raise, such as transient network or memory errors.

        Args:
            inner: The backend that does the work.
            attempts: Total attempts per call.
            delay: Seconds to wait before the first retry; doubles after each failure.
        """
        super().__init__(inner)
        self.attempts = attempts
        self.delay = delay

    def call(self, kind: str, requests: list[Any], method: Callable[[list[Any]], list[Any]]) -> list[Any]:
        """Calls the backend, retrying with exponential backoff, and re-raises the last error."""
        wait = self.delay
        for attempt in range(1, self.attempts + 1):
            try:
                return method(requests)
            except Exception:
                if attempt == self.attempts:
                    raise
                time.sleep(wait)
                wait *= 2
        return []


class Budgeted(Wrapper):

    def __init__(self, inner: Backend, max_requests: int):
        """Stops a run once it has sent more requests than allowed.

        Args:
            inner: The backend that does the work.
            max_requests: Most requests, of all kinds, before raising BudgetExceeded.
        """
        super().__init__(inner)
        self.max_requests = max_requests
        self.used = 0

    def call(self, kind: str, requests: list[Any], method: Callable[[list[Any]], list[Any]]) -> list[Any]:
        """Counts requests and raises before a call that would exceed the budget."""
        if self.used + len(requests) > self.max_requests:
            raise BudgetExceeded(f"request budget of {self.max_requests} exceeded")
        self.used += len(requests)
        return method(requests)


class Profiled(Wrapper):

    def __init__(self, inner: Backend):
        """Records how many requests and calls each kind of request took, and how long."""
        super().__init__(inner)
        self.requests: dict[str, int] = defaultdict(int)
        self.calls: dict[str, int] = defaultdict(int)
        self.seconds: dict[str, float] = defaultdict(float)

    def call(self, kind: str, requests: list[Any], method: Callable[[list[Any]], list[Any]]) -> list[Any]:
        """Times one backend call."""
        start = time.perf_counter()
        try:
            return method(requests)
        finally:
            self.seconds[kind] += time.perf_counter() - start
            self.calls[kind] += 1
            self.requests[kind] += len(requests)

    def report(self) -> str:
        """Returns a table of requests, batches, total seconds and seconds per request by kind."""
        lines = ["kind\trequests\tbatches\tseconds\tper request"]
        for kind in KINDS:
            if self.calls[kind]:
                per = self.seconds[kind] / self.requests[kind]
                lines.append(f"{kind}\t{self.requests[kind]}\t{self.calls[kind]}\t{self.seconds[kind]:.2f}\t{per:.3f}")
        return "\n".join(lines)
