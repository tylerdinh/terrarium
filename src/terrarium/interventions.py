from collections.abc import Callable

from terrarium.context import StepContext
from terrarium.entity import Entity
from terrarium.events import EntityRemoved, InterventionApplied
from terrarium.spaces.base import Space


class Intervention:
    name = "intervention"

    def __init__(self, every: int = 1, start: int = 1, stop: int | None = None):
        """Creates an action on the world that runs on a schedule, at the end of a step.

        Args:
            every: Run after every this many steps.
            start: The first 1-based step after which it may run.
            stop: The last 1-based step after which it may run, or None for no limit.
        """
        self.every = every
        self.start = start
        self.stop = stop

    def due(self, step: int) -> bool:
        """Returns whether the intervention runs after a 1-based step."""
        if step < self.start or (self.stop is not None and step > self.stop):
            return False
        return (step - self.start) % self.every == 0

    def apply(self, entities: list[Entity], space: Space, context: StepContext) -> None:
        """Acts on the world; subclasses log what they did with InterventionApplied."""


class Broadcast(Intervention):
    name = "broadcast"

    def __init__(self, message: str, every: int = 1, start: int = 1, stop: int | None = None):
        """Creates an intervention that tells every active entity the same message, such as a fact-check.

        Args:
            message: What every entity observes.
            every: Run after every this many steps.
            start: The first 1-based step after which it may run.
            stop: The last 1-based step after which it may run, or None for no limit.
        """
        super().__init__(every, start, stop)
        self.message = message

    def apply(self, entities: list[Entity], space: Space, context: StepContext) -> None:
        """Delivers the message to every active entity's memory, effective from the next step."""
        targets = [entity for entity in entities if entity.active]
        for entity in targets:
            entity.observe(f"[step {context.t + 1}] Announcement: {self.message}", "observation")
        context.log.emit(InterventionApplied, targets=[e.id for e in targets], name=self.name, detail=self.message)


class Remove(Intervention):
    name = "remove"

    def __init__(
        self,
        choose: Callable[[list[Entity], StepContext], list[Entity]],
        reason: str = "removed",
        every: int = 1,
        start: int = 1,
        stop: int | None = None,
    ):
        """Creates an intervention that takes entities out of the simulation, such as a quarantine.

        Args:
            choose: Picks the entities to remove from the active ones.
            reason: Why they are removed, as logged.
            every: Run after every this many steps.
            start: The first 1-based step after which it may run.
            stop: The last 1-based step after which it may run, or None for no limit.
        """
        super().__init__(every, start, stop)
        self.choose = choose
        self.reason = reason

    def apply(self, entities: list[Entity], space: Space, context: StepContext) -> None:
        """Deactivates the chosen entities and takes them out of the space."""
        chosen = self.choose([entity for entity in entities if entity.active], context)
        for entity in chosen:
            entity.active = False
            space.remove(entity)
            context.log.emit(EntityRemoved, actor=entity.id, reason=self.reason)
        context.log.emit(InterventionApplied, targets=[e.id for e in chosen], name=self.name, detail=self.reason)
