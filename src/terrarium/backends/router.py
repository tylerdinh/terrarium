from collections import defaultdict
from dataclasses import dataclass, replace
from fnmatch import fnmatchcase
from typing import Any

from terrarium.backends.base import Backend, describe_backend
from terrarium.requests import Choose, Embed, Generate, Request, Score, Usage


@dataclass(frozen=True)
class Rule:
    backend: str
    owner: str = "*"
    purpose: str = "*"

    def matches(self, request: Request) -> bool:
        """Tells whether a request's owner and purpose both match this rule's glob patterns."""
        return fnmatchcase(request.owner, self.owner) and fnmatchcase(request.purpose, self.purpose)


class Router:

    def __init__(self, backends: dict[str, Backend], rules: list[Rule], default: str):
        """Sends each request to a backend chosen by the first rule that matches it.

        Rules match on the request's owner, the key of the routine that asked (usually an
        entity id, such as `a3` or `resolve:a3`), and on its purpose (such as `probe:stance`),
        with glob patterns. Requests no rule matches go to the default backend. Each
        answered request's usage names the backend that answered it.

        Args:
            backends: The backends by name; one backend may be listed under several names.
            rules: The rules, tried in order.
            default: The name of the backend for requests no rule matches.

        Raises:
            ValueError: If the default or a rule names a backend that is not listed.
        """
        for name in [default, *(rule.backend for rule in rules)]:
            if name not in backends:
                raise ValueError(f"router has no backend named {name!r}")
        self.backends = dict(backends)
        self.rules = list(rules)
        self.default = default
        others = [name for name in self.backends if name != default]
        self.name = f"router({','.join([default, *others])})"

    def describe(self) -> dict[str, Any]:
        """Returns every routed backend's description, the rules in order, and the default, for the run log."""
        return {
            "name": self.name,
            "default": self.default,
            "rules": [{"owner": rule.owner, "purpose": rule.purpose, "backend": rule.backend} for rule in self.rules],
            "backends": {name: describe_backend(backend) for name, backend in self.backends.items()},
        }

    def route(self, request: Request) -> str:
        """Returns the name of the backend that answers a request."""
        for rule in self.rules:
            if rule.matches(request):
                return rule.backend
        return self.default

    def _dispatch(self, kind: str, requests: list[Any]) -> list[Any]:
        """Splits a batch by backend, calls each backend once with its share, and reassembles the answers in order."""
        positions: dict[str, list[int]] = defaultdict(list)
        for position, request in enumerate(requests):
            positions[self.route(request)].append(position)
        answers: list[Any] = [None] * len(requests)
        for name, group in positions.items():
            method = getattr(self.backends[name], kind)
            outputs = method([requests[position] for position in group])
            for position, output in zip(group, outputs, strict=True):
                answers[position] = output
                request = requests[position]
                request.usage = replace(request.usage or Usage(), backend=name)
        return answers

    def generate(self, requests: list[Generate]) -> list[str]:
        """Generates replies, each from its routed backend."""
        return self._dispatch("generate", requests)

    def choose(self, requests: list[Choose]) -> list[int]:
        """Chooses options, each with its routed backend."""
        return self._dispatch("choose", requests)

    def score(self, requests: list[Score]) -> list[float]:
        """Scores requests, each with its routed backend."""
        return self._dispatch("score", requests)

    def embed(self, requests: list[Embed]) -> list[list[float]]:
        """Embeds texts, each with its routed backend."""
        return self._dispatch("embed", requests)
