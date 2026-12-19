from collections.abc import Callable
from typing import Any

from terrarium.entity import ActionSpec, Component

BIG_FIVE = ["openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism"]


class Persona(Component):
    label = "Who you are"

    def __init__(self, description: str = "", traits: dict[str, str] | None = None):
        """Creates the component that describes who the entity is.

        Args:
            description: Free-text background.
            traits: Trait name to level, such as {"openness": "high"}.
        """
        self.description = description
        self.traits = traits or {}

    def pre_act(self, spec: ActionSpec) -> str:
        """Returns the background and traits as one paragraph."""
        parts = [self.description] if self.description else []
        if self.traits:
            parts.append("Personality: " + ", ".join(f"{level} {trait}" for trait, level in self.traits.items()) + ".")
        return " ".join(parts)


class Instructions(Component):
    label = "Your goal"

    def __init__(self, text: str):
        """Creates the component that gives the entity a fixed goal or rule.

        Args:
            text: The instruction shown before every decision.
        """
        self.text = text

    def pre_act(self, spec: ActionSpec) -> str:
        """Returns the instruction text."""
        return self.text


class RecentMemory(Component):
    label = "What you remember"

    def __init__(self, limit: int = 3):
        """Creates a short memory that keeps only the latest observations.

        Observations become visible from the next step, after update.

        Args:
            limit: How many observations to keep.
        """
        self.limit = limit
        self.items: list[str] = []
        self._pending: list[str] = []

    def observe(self, observation: str, kind: str = "observation") -> None:
        """Buffers an observation until the end of the step."""
        self._pending.append(observation)

    def update(self) -> None:
        """Commits buffered observations and drops the oldest beyond the limit."""
        self.items = (self.items + self._pending)[-self.limit:] if self.limit > 0 else []
        self._pending = []

    def pre_act(self, spec: ActionSpec) -> str:
        """Returns remembered observations, oldest first, or a note that there are none."""
        return "\n".join(self.items) if self.items else "Nothing yet."

    def get_state(self) -> dict[str, Any]:
        """Returns the remembered and buffered observations."""
        return {"items": list(self.items), "pending": list(self._pending)}

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores remembered and buffered observations."""
        self.items = list(state.get("items", []))
        self._pending = list(state.get("pending", []))


class StatePrompt(Component):

    def __init__(self, render: Callable[[dict[str, Any]], str], label: str = "Your view"):
        """Creates the component that turns the entity's committed state into prompt text.

        Args:
            render: Builds the text from the entity's state variables.
            label: Heading shown above the text.
        """
        self.render = render
        self.label = label

    def pre_act(self, spec: ActionSpec) -> str:
        """Returns the text for the entity's current state."""
        return self.render(self.entity.state)
