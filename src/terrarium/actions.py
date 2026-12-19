from typing import Any, Literal

from terrarium.context import StepContext
from terrarium.entity import ActionSpec, Entity
from terrarium.events import ActionResolved
from terrarium.requests import Generate, Routine, ask


class Resolver:
    name = "direct"

    def resolve(self, entity: Entity, attempt: str, context: StepContext) -> Routine:
        """Turns an entity's attempted action into what actually happens.

        The default applies the attempt as stated; subclasses can consult the model or rules.

        Args:
            entity: The entity acting.
            attempt: What the entity tried to do, in its own words.
            context: The step's scheduler, log and random streams.

        Returns:
            A routine that returns the outcome, in the third person.
        """
        return f"{entity.name}: {attempt}"
        yield

    def get_state(self) -> dict[str, Any]:
        """Returns the resolver's changing state, for snapshots."""
        return {}

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores the resolver's changing state from a snapshot."""


class Narrator(Resolver):
    name = "narrator"

    def __init__(self, premise: str, history: int = 8, max_tokens: int = 120):
        """Creates a model-based resolver that narrates what happens when entities act freely.

        It sees the premise, the recent course of events and the attempt, and decides the
        outcome, including when an attempt fails or has consequences the actor didn't intend.

        Args:
            premise: The situation, as the narrator should understand it.
            history: How many recent outcomes the narrator keeps in mind.
            max_tokens: Longest outcome.
        """
        self.premise = premise
        self.history = history
        self.max_tokens = max_tokens
        self.events: list[str] = []
        self._pending: list[str] = []

    def resolve(self, entity: Entity, attempt: str, context: StepContext) -> Routine:
        """Asks the model for the outcome of one attempt, given the story so far."""
        story = "\n".join(self.events[-self.history:]) or "Nothing has happened yet."
        outcome = yield from ask(
            Generate(
                [
                    {
                        "role": "system",
                        "content": "You are the impartial narrator of a simulation. Decide what actually happens when a character "
                        "tries something. Be realistic: attempts can fail or have side effects. Answer in one or two "
                        "sentences in the third person, describing only the outcome.",
                    },
                    {
                        "role": "user",
                        "content": f"Premise:\n{self.premise}\n\nWhat has happened so far:\n{story}\n\n"
                        f"{entity.name} attempts: {attempt}\n\nWhat happens?",
                    },
                ],
                "narrate",
                max_tokens=self.max_tokens,
                fallback=f"{entity.name} tries: {attempt}",
            )
        )
        self._pending.append(outcome)
        return outcome

    def commit(self) -> None:
        """Adds this step's outcomes to the story, so every resolution in a step sees the same past."""
        self.events.extend(self._pending)
        self._pending = []

    def get_state(self) -> dict[str, Any]:
        """Returns the story so far."""
        return {"events": list(self.events)}

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores the story so far."""
        self.events = list(state.get("events", []))
        self._pending = []


class FreeActions:

    def __init__(
        self,
        resolver: Resolver | None = None,
        call_to_action: str = "What do you do next? Describe one concrete action in a sentence, in the first person.",
        audience: Literal["all", "self"] = "all",
    ):
        """Creates the protocol where every entity taking part states a free-text action each step.

        All attempts are gathered in one batch, then all are resolved in one batch.

        Args:
            resolver: Turns attempts into outcomes; applies them as stated by default.
            call_to_action: The question each entity answers.
            audience: Whether every active entity observes each outcome, or only the actor.
        """
        self.resolver = resolver or Resolver()
        self.call_to_action = call_to_action
        self.audience = audience

    def run(self, entities: list[Entity], context: StepContext) -> list[tuple[Entity, str, str]]:
        """Collects and resolves this step's actions, logs them, and lets entities observe the outcomes.

        Args:
            entities: The entities taking part this step.
            context: The step's scheduler, log and random streams.

        Returns:
            (entity, attempt, outcome) for each actor, in order.
        """
        actors = [entity for entity in entities if entity.active]
        spec = ActionSpec(self.call_to_action, purpose="act", max_tokens=80)
        attempts = context.scheduler.run({entity.id: entity.act(spec) for entity in actors})
        outcomes = context.scheduler.run(
            {f"resolve:{entity.id}": self.resolver.resolve(entity, str(attempts[entity.id]), context) for entity in actors}
        )
        if isinstance(self.resolver, Narrator):
            self.resolver.commit()
        results = []
        for entity in actors:
            attempt = str(attempts[entity.id])
            outcome = str(outcomes[f"resolve:{entity.id}"])
            context.log.emit(ActionResolved, actor=entity.id, attempt=attempt, outcome=outcome, resolver=self.resolver.name)
            watchers = actors if self.audience == "all" else [entity]
            for watcher in watchers:
                watcher.observe(f"[step {context.t + 1}] {outcome}", "observation")
            results.append((entity, attempt, outcome))
        return results
