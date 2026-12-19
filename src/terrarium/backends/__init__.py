import importlib

from terrarium.backends.base import Backend
from terrarium.backends.fake import FakeBackend
from terrarium.backends.router import Router, Rule
from terrarium.backends.wrappers import Budgeted, BudgetExceeded, Profiled, Retrying

__all__ = [
    "Backend",
    "BudgetExceeded",
    "Budgeted",
    "FakeBackend",
    "Profiled",
    "Retrying",
    "Router",
    "Rule",
    "make_backend",
]


def make_backend(name: str, **options) -> Backend:
    """Creates a backend by name.

    The Hugging Face and OpenAI-compatible backends are imported only when asked for,
    so their dependencies are needed only by runs that use them.

    Args:
        name: "fake", "hf" or "openai".
        **options: Settings passed to the backend.

    Returns:
        The backend.

    Raises:
        ValueError: If no backend has that name.
    """
    if name == "fake":
        return FakeBackend(**options)
    if name == "hf":
        return importlib.import_module("terrarium.backends.hf").HuggingFaceBackend(**options)
    if name == "openai":
        return importlib.import_module("terrarium.backends.openai").OpenAIBackend(**options)
    raise ValueError(f"unknown backend {name!r}")
