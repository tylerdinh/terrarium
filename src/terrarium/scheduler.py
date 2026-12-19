from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from terrarium.backends.base import Backend
from terrarium.events import ModelCall
from terrarium.log import EventLog
from terrarium.requests import Choose, Embed, Generate, Request, Routine, Score, Usage, fallback_of
from terrarium.rng import derive_seed


@dataclass
class _Pending:
    key: str
    index: int
    request: Request
    attempts: int = 0
    raw: Any = None
    usage: Usage = field(default_factory=Usage)


class Scheduler:

    def __init__(self, backend: Backend, log: EventLog, seed: int, max_attempts: int = 3, batch_size: int = 0):
        """Creates the scheduler that runs routines in lockstep and batches their model requests.

        Args:
            backend: The model backend that answers requests.
            log: The event log that receives one model_call event per request.
            seed: The run seed that request seeds are derived from.
            max_attempts: Attempts per request before its fallback is used.
            batch_size: Most requests sent to the backend in one call; 0 means no limit.
        """
        self.backend = backend
        self.log = log
        self.seed = seed
        self.max_attempts = max_attempts
        self.batch_size = batch_size
        self._counters: dict[str, int] = defaultdict(int)
        self._counter_step = -1

    def run(self, routines: dict[str, Routine]) -> dict[str, Any]:
        """Advances every routine in lockstep until all finish, batching their requests each round.

        In each round every unfinished routine runs until it yields a request or a list
        of requests. All yielded requests are answered together, then each routine
        receives its answers. Routines are advanced and answered in the order of the
        mapping, so results never depend on timing.

        Args:
            routines: Routines keyed by the id of the entity or rule that owns them.

        Returns:
            Each routine's return value, keyed like the input.
        """
        if self._counter_step != self.log.t:
            self._counters.clear()
            self._counter_step = self.log.t
        active = dict(routines)
        replies: dict[str, Any] = {key: None for key in routines}
        results: dict[str, Any] = {}
        while active:
            batch: list[_Pending] = []
            shapes: dict[str, bool] = {}
            for key in list(active):
                try:
                    yielded = active[key].send(replies[key])
                except StopIteration as stop:
                    results[key] = stop.value
                    del active[key]
                    continue
                is_list = isinstance(yielded, list)
                requests = yielded if is_list else [yielded]
                shapes[key] = is_list
                for index, request in enumerate(requests):
                    batch.append(_Pending(key, index, request))
            if not batch:
                continue
            values = self._resolve(batch)
            grouped: dict[str, list[Any]] = defaultdict(list)
            for pending in batch:
                grouped[pending.key].append(values[id(pending)])
            for key, is_list in shapes.items():
                replies[key] = grouped[key] if is_list else grouped[key][0]
        return {key: results[key] for key in routines}

    def _resolve(self, batch: list[_Pending]) -> dict[int, Any]:
        """Answers a batch of requests, retrying unusable answers and falling back after max_attempts."""
        for pending in batch:
            counter = self._counters[pending.key]
            self._counters[pending.key] += 1
            pending.request.seed = derive_seed(self.seed, self.log.t, pending.key, counter)
            pending.request.owner = pending.key
        values: dict[int, Any] = {}
        unresolved = list(batch)
        while unresolved:
            for pending in unresolved:
                pending.request.usage = None
            raws = self._call_backend([p.request for p in unresolved])
            retry = []
            for pending, raw in zip(unresolved, raws):
                pending.attempts += 1
                pending.raw = raw
                pending.usage = pending.usage.plus(pending.request.usage)
                try:
                    values[id(pending)] = pending.request.interpret(raw)
                    self._record(pending, values[id(pending)], fallback=False)
                except (ValueError, TypeError):
                    if pending.attempts >= self.max_attempts:
                        values[id(pending)] = fallback_of(pending.request)
                        self._record(pending, values[id(pending)], fallback=True)
                    else:
                        pending.request.seed = derive_seed(pending.request.seed, "retry", pending.attempts)
                        retry.append(pending)
            unresolved = retry
        return values

    def _call_backend(self, requests: list[Request]) -> list[Any]:
        """Sends requests to the backend grouped by kind and chunked by batch_size, preserving order."""
        answers: list[Any] = [None] * len(requests)
        by_kind: dict[str, list[int]] = defaultdict(list)
        for position, request in enumerate(requests):
            by_kind[request.kind].append(position)
        methods = {
            "generate": self.backend.generate,
            "choose": self.backend.choose,
            "score": self.backend.score,
            "embed": self.backend.embed,
        }
        for kind, positions in by_kind.items():
            size = self.batch_size or len(positions)
            for start in range(0, len(positions), size):
                chunk = positions[start:start + size]
                outputs = methods[kind]([requests[p] for p in chunk])
                for position, output in zip(chunk, outputs):
                    answers[position] = output
        return answers

    def _record(self, pending: _Pending, value: Any, fallback: bool) -> None:
        """Logs one finished request as a model_call event."""
        request = pending.request
        messages: list[dict[str, str]] = []
        options: list[str] = []
        if isinstance(request, (Generate, Choose, Score)):
            messages = request.messages
        if isinstance(request, Choose):
            options = request.options
        if isinstance(request, Embed):
            messages = [{"role": "user", "content": request.text}]
        self.log.emit(
            ModelCall,
            actor=pending.key,
            purpose=request.purpose,
            kind=request.kind,
            messages=messages,
            options=options,
            raw=None if isinstance(request, Embed) else pending.raw,
            value=None if isinstance(request, Embed) else value,
            attempts=pending.attempts,
            fallback=fallback,
            tokens_in=pending.usage.tokens_in,
            tokens_out=pending.usage.tokens_out,
            seconds=pending.usage.seconds,
            backend=pending.usage.backend or self.backend.name,
        )
