import json
import os
import re
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from terrarium.requests import Choose, Embed, Generate, Message, Score, Usage

THINK = re.compile(r"<think>.*?</think>", re.DOTALL)
NUMBER = re.compile(r"-?\d+")
PUNCTUATION = " \t\r\n\"'`*_.,:;!-"
SEED_MASK = 0x7FFFFFFF


def strip_thinking(text: str) -> str:
    """Removes a reasoning model's `<think>` sections and returns the answer that follows them."""
    return THINK.sub("", text).split("</think>")[-1].strip()


def with_instruction(messages: list[Message], instruction: str) -> list[Message]:
    """Returns a copy of chat messages with an instruction added to the last user message.

    The instruction is appended to the final user message rather than sent as a new one,
    because some chat templates reject two user messages in a row.

    Args:
        messages: The request's chat messages.
        instruction: The text to add.

    Returns:
        The new messages; the input is not changed.
    """
    copied = [dict(message) for message in messages]
    if copied and copied[-1].get("role") == "user":
        copied[-1]["content"] = f"{copied[-1].get('content', '')}\n\n{instruction}"
    else:
        copied.append({"role": "user", "content": instruction})
    return copied


def match_option(reply: str, options: list[str]) -> int:
    """Finds which option a free-text reply names.

    Tries an exact match, then a case-insensitive one, then an option that appears in
    the reply as whole words. An option contained in another matching option (such as
    "Ada" in "Adam") yields to the longer one.

    Args:
        reply: The model's reply.
        options: The options the model was asked to pick from.

    Returns:
        The option's index, or -1 when no option or more than one option matches.
    """
    candidates = [reply.strip(), reply.strip(PUNCTUATION)]
    for candidate in candidates:
        if candidate in options:
            return options.index(candidate)
    folded = [option.casefold() for option in options]
    for candidate in candidates:
        if candidate.casefold() in folded:
            return folded.index(candidate.casefold())
    found = [
        index
        for index, option in enumerate(options)
        if option.strip() and re.search(rf"(?<!\w){re.escape(option.strip())}(?!\w)", reply, re.IGNORECASE)
    ]
    found = [i for i in found if not any(i != j and folded[i] in folded[j] for j in found)]
    return found[0] if len(found) == 1 else -1


def parse_score(reply: str, low: int, high: int) -> float:
    """Reads a whole number from low to high in a reply and scales it to [0, 1].

    Args:
        reply: The model's reply.
        low: The smallest allowed answer.
        high: The largest allowed answer.

    Returns:
        The scaled answer, or -1.0 when the reply holds no number in range or several
        different ones, so the request is retried.
    """
    in_range = {int(text) for text in NUMBER.findall(reply) if low <= int(text) <= high}
    if len(in_range) != 1:
        return -1.0
    return (in_range.pop() - low) / max(high - low, 1)


def _retry_after(header: str | None, default: float) -> float:
    """Reads a Retry-After header given in seconds, falling back to a default delay."""
    try:
        return max(0.0, float(header)) if header is not None else default
    except ValueError:
        return default


class OpenAIBackend:
    name = "openai"

    def __init__(
        self,
        model: str | None = None,
        base_url: str = "https://api.openai.com/v1",
        api_key_env: str = "OPENAI_API_KEY",
        temperature: float | None = None,
        max_concurrency: int = 8,
        timeout: float = 120.0,
        extra_body: dict[str, Any] | None = None,
        embedding_model: str | None = None,
        token_field: str | None = None,
        retries: int = 5,
        retry_delay: float = 1.0,
    ):
        """Answers requests through a server that speaks the OpenAI Chat Completions and Embeddings APIs.

        Works with vLLM, Ollama, LM Studio, the llama.cpp server, OpenRouter, OpenAI and
        Anthropic's OpenAI-compatible endpoint. Requests in a batch are sent concurrently
        and answered in order. Token counts come from each response's `usage`.

        Args:
            model: The model name the server expects.
            base_url: The API root, ending before `/chat/completions`.
            api_key_env: The environment variable holding the API key; without it no key is sent.
            temperature: Sampling temperature, or None to use the server's default.
            max_concurrency: Most requests in flight at once.
            timeout: Seconds to wait for one HTTP response.
            extra_body: Extra fields merged into every chat request, such as
                `{"chat_template_kwargs": {"enable_thinking": false}}`.
            embedding_model: The model for embed requests; defaults to `model`.
            token_field: The request field that limits reply length; by default
                `max_completion_tokens` for api.openai.com, whose newer models reject
                `max_tokens`, and `max_tokens` everywhere else.
            retries: Retries for rate limits (HTTP 429), server errors (5xx) and network errors.
            retry_delay: Seconds before the first retry; doubles after each one unless
                the server sends Retry-After.

        Raises:
            ValueError: If no model is given.
        """
        if not model:
            raise ValueError("the openai backend needs a model: --model NAME or openai:NAME")
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.temperature = temperature
        self.max_concurrency = max(1, int(max_concurrency))
        self.timeout = timeout
        self.extra_body = dict(extra_body or {})
        self.embedding_model = embedding_model or model
        default_field = "max_completion_tokens" if "api.openai.com" in self.base_url else "max_tokens"
        self.token_field = token_field or default_field
        self.retries = retries
        self.retry_delay = retry_delay
        self._api_key = os.environ.get(api_key_env)

    def describe(self) -> dict[str, Any]:
        """Returns the model, server and request settings for the run log, without the API key."""
        return {
            "name": self.name,
            "model": self.model,
            "base_url": self.base_url,
            "temperature": self.temperature,
            "embedding_model": self.embedding_model,
            "extra_body": self.extra_body,
        }

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Posts JSON to the server and returns the decoded reply, retrying transient failures.

        Args:
            path: The endpoint path, such as `/chat/completions`.
            payload: The request body.

        Returns:
            The decoded JSON response.

        Raises:
            RuntimeError: If the server rejects the request or stays unavailable after every retry.
        """
        url = self.base_url + path
        body = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        wait = self.retry_delay
        for attempt in range(self.retries + 1):
            request = urllib.request.Request(url, data=body, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    return json.loads(response.read())
            except urllib.error.HTTPError as error:
                detail = error.read().decode("utf-8", errors="replace")[:500]
                if not (error.code == 429 or error.code >= 500) or attempt == self.retries:
                    raise RuntimeError(f"{url} answered HTTP {error.code}: {detail}") from None
                delay = _retry_after(error.headers.get("Retry-After"), wait)
            except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
                if attempt == self.retries:
                    reason = getattr(error, "reason", error)
                    raise RuntimeError(f"could not reach {url}: {reason}") from None
                delay = wait
            time.sleep(delay)
            wait *= 2
        raise RuntimeError(f"could not reach {url}")

    def _chat(self, messages: list[Message], max_tokens: int, seed: int) -> tuple[str, Usage]:
        """Sends one chat completion and returns the reply text, without thinking, and its usage."""
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            self.token_field: max_tokens,
            "seed": seed & SEED_MASK,
        }
        if self.temperature is not None:
            payload["temperature"] = self.temperature
        payload.update(self.extra_body)
        start = time.perf_counter()
        data = self._post("/chat/completions", payload)
        seconds = time.perf_counter() - start
        choices = data.get("choices") or [{}]
        content = (choices[0].get("message") or {}).get("content") or ""
        usage = data.get("usage") or {}
        return strip_thinking(content), Usage(
            tokens_in=usage.get("prompt_tokens"),
            tokens_out=usage.get("completion_tokens"),
            seconds=seconds,
        )

    def _map(self, function: Callable[[Any], Any], requests: list[Any]) -> list[Any]:
        """Applies a function to every request concurrently and returns the results in input order."""
        if len(requests) <= 1:
            return [function(request) for request in requests]
        with ThreadPoolExecutor(max_workers=min(self.max_concurrency, len(requests))) as pool:
            return list(pool.map(function, requests))

    def _generate_one(self, request: Generate) -> str:
        """Answers one generate request."""
        text, request.usage = self._chat(request.messages, request.max_tokens, request.seed)
        return text

    def _choose_one(self, request: Choose) -> int:
        """Asks for one of the options by name and matches the reply to an option index."""
        listing = "\n".join(f"- {option}" for option in request.options)
        instruction = f"Answer with exactly one of these options, written exactly as shown, and nothing else:\n{listing}"
        longest = max((len(option) for option in request.options), default=0)
        text, request.usage = self._chat(with_instruction(request.messages, instruction), max(16, longest + 8), request.seed)
        return match_option(text, request.options)

    def _score_one(self, request: Score) -> float:
        """Asks for a whole number in the request's range and scales it to [0, 1]."""
        instruction = f"Answer with a single whole number from {request.low} to {request.high}, and nothing else."
        text, request.usage = self._chat(with_instruction(request.messages, instruction), 16, request.seed)
        return parse_score(text, request.low, request.high)

    def _embed_one(self, request: Embed) -> list[float]:
        """Embeds one text with the embeddings endpoint."""
        start = time.perf_counter()
        data = self._post("/embeddings", {"model": self.embedding_model, "input": request.text})
        tokens_in = (data.get("usage") or {}).get("prompt_tokens")
        request.usage = Usage(
            tokens_in=tokens_in,
            tokens_out=None if tokens_in is None else 0,
            seconds=time.perf_counter() - start,
        )
        items = data.get("data") or [{}]
        return list(items[0].get("embedding") or [])

    def generate(self, requests: list[Generate]) -> list[str]:
        """Generates one reply per request, sending them concurrently."""
        return self._map(self._generate_one, requests)

    def choose(self, requests: list[Choose]) -> list[int]:
        """Picks an option per request by matching the model's reply; -1 when nothing matches, so it is retried."""
        return self._map(self._choose_one, requests)

    def score(self, requests: list[Score]) -> list[float]:
        """Scores each request from the number the model answers; -1.0 when unreadable, so it is retried."""
        return self._map(self._score_one, requests)

    def embed(self, requests: list[Embed]) -> list[list[float]]:
        """Embeds each request's text, sending them concurrently."""
        return self._map(self._embed_one, requests)

