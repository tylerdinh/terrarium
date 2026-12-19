import importlib

from terrarium.backends.base import Backend
from terrarium.backends.fake import FakeBackend
from terrarium.backends.wrappers import Budgeted, BudgetExceeded, Profiled, Retrying

__all__ = ["Backend", "BudgetExceeded", "Budgeted", "FakeBackend", "Profiled", "Retrying", "make_backend"]


def make_backend(name: str, **options) -> Backend:
    """Creates a backend by name.

    The Hugging Face backend is imported only when asked for, so its heavy optional
    dependencies are needed only by runs that use it.

    Args:
        name: "fake" or "hf".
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
    raise ValueError(f"unknown backend {name!r}")
