from collections.abc import Callable
from typing import Any

from terrarium.context import StepContext
from terrarium.entity import ActionSpec, Component, Entity
from terrarium.events import Announced, Told


class Secrets(Component):
    label = "What you know"

    def __init__(self, facts: dict[str, Any] | None = None, render: Callable[[dict[str, Any]], str] | None = None):
        """Creates an entity's private knowledge: what it believes, which may differ from the truth.

        Facts are what the entity believes about itself and the world, such as the role it
        thinks it has. Things it is told privately are kept for the whole run, unlike
        short memories. New knowledge becomes visible at the next commit.

        Args:
            facts: Starting beliefs.
            render: Turns the facts into prompt text; by default each fact is listed.
        """
        self.facts = dict(facts or {})
        self.told: list[str] = []
        self.render = render
        self._pending: list[str] = []

    def learn(self, text: str) -> None:
        """Buffers something the entity was told privately."""
        self._pending.append(text)

    def update(self) -> None:
        """Commits what the entity was told since the last commit."""
        self.told.extend(self._pending)
        self._pending = []

    def pre_act(self, spec: ActionSpec) -> str:
        """Returns the entity's beliefs and everything it has been told privately."""
        intro = self.render(self.facts) if self.render else "\n".join(f"{key}: {value}" for key, value in self.facts.items())
        told = "\n".join(f"- {item}" for item in self.told)
        return f"{intro}\n\nWhat you have been told privately:\n{told}" if told else intro

    def get_state(self) -> dict[str, Any]:
        """Returns beliefs and private information."""
        return {"facts": dict(self.facts), "told": list(self.told), "pending": list(self._pending)}

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores beliefs and private information."""
        self.facts = dict(state.get("facts", {}))
        self.told = list(state.get("told", []))
        self._pending = list(state.get("pending", []))


def tell(entity: Entity, text: str, context: StepContext, source: str = "game master") -> None:
    """Gives one entity private information, logged with its audience.

    The entity's Secrets component keeps it, if it has one, and its memory observes it.

    Args:
        entity: Who is told.
        text: What they are told.
        context: The step context, for the log.
        source: Who tells them, for the log.
    """
    for component in entity.components:
        if isinstance(component, Secrets):
            component.learn(text)
    entity.observe(f"[step {context.t + 1}] {text}", "told")
    context.log.emit(Told, targets=[entity.id], text=text, source=source)


def announce(entities: list[Entity], text: str, context: StepContext) -> None:
    """Tells every given entity the same thing publicly, logged once.

    Args:
        entities: Who hears the announcement.
        text: The announcement.
        context: The step context, for the log.
    """
    for entity in entities:
        entity.observe(f"[step {context.t + 1}] Announcement: {text}", "observation")
    context.log.emit(Announced, targets=[entity.id for entity in entities], text=text)
