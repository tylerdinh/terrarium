from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Literal

from terrarium.context import StepContext
from terrarium.conversations import Scene
from terrarium.entity import ActionSpec, Entity
from terrarium.events import ProbeAnswered, StateChanged


@dataclass
class ProbeResult:
    entity: Entity
    probe: str
    answer: Any
    value: Any
    scene: Scene | None

    def partners(self) -> list[Entity]:
        """Returns the other participants of the scene the probe followed."""
        if self.scene is None:
            return []
        return [other for other in self.scene.participants if other is not self.entity]


@dataclass
class StateChange:
    entity: Entity
    variable: str
    new: Any
    cause: str


class Probe:

    def __init__(
        self,
        name: str,
        question: str,
        kind: Literal["yes_no", "choice", "number", "free"] = "yes_no",
        options: list[str] | Callable[[Entity, list[Entity]], list[str]] | None = None,
        values: Mapping[Any, Any] | Callable[[Any], Any] | None = None,
        after: Literal["conversation", "step"] = "conversation",
        eligible: Callable[[Entity], bool] | None = None,
    ):
        """Creates a structured question that measures what an entity thinks.

        Args:
            name: Identifier used in the log and by update rules.
            question: The question asked.
            kind: How the entity answers.
            options: The options for a choice question, or a function of the entity asked
                and everyone taking part, for options that change during the run.
            values: Maps an answer to the measured value, as a mapping or a function; the
                answer itself is the value when omitted.
            after: Ask after each conversation an entity took part in, or of every
                active entity once per step.
            eligible: Decides who is asked; every active entity by default.
        """
        self.name = name
        self.question = question
        self.kind = kind
        self.options = options or []
        self.values = values
        self.after = after
        self.eligible = eligible or (lambda entity: entity.active)

    def spec(self, scene: Scene | None, entity: Entity | None = None, entities: list[Entity] | None = None) -> ActionSpec:
        """Builds the decision that asks the question, showing the conversation when there is one."""
        situation = f"You just had this conversation:\n{scene.transcript()}" if scene else ""
        options = self.options(entity, entities or []) if callable(self.options) else self.options
        return ActionSpec(
            self.question,
            kind=self.kind,
            options=options,
            situation=situation,
            purpose=f"probe:{self.name}",
            max_tokens=40,
        )

    def value(self, answer: Any) -> Any:
        """Maps an answer to the measured value."""
        if self.values is None:
            return answer
        if callable(self.values):
            return self.values(answer)
        return self.values.get(answer)

    def run(self, scenes: list[Scene], entities: list[Entity], context: StepContext) -> list[ProbeResult]:
        """Asks the question of everyone it applies to this step, in one batch per round.

        Args:
            scenes: This step's finished conversation scenes.
            entities: The entities taking part this step.
            context: The step's scheduler, log and random streams.

        Returns:
            One result per entity asked, in a fixed order.
        """
        targets: list[tuple[Entity, Scene | None]]
        if self.after == "conversation":
            targets = [(entity, scene) for scene in scenes for entity in scene.participants if self.eligible(entity)]
        else:
            targets = [(entity, None) for entity in entities if self.eligible(entity)]
        answers = context.scheduler.run(
            {entity.id: entity.act(self.spec(scene, entity, entities)) for entity, scene in targets}
        )
        results = []
        for entity, scene in targets:
            answer = answers[entity.id]
            result = ProbeResult(entity, self.name, answer, self.value(answer), scene)
            context.log.emit(
                ProbeAnswered,
                actor=entity.id,
                targets=[other.id for other in result.partners()],
                probe=self.name,
                answer=answer,
                value=result.value,
                scene_id=scene.id if scene else None,
            )
            results.append(result)
        return results


class UpdateRule:

    def apply(self, results: list[ProbeResult], context: StepContext) -> list[StateChange]:
        """Turns this step's probe results into state changes, applied at the end of the step.

        Entity state has not changed yet when this runs, so it reflects the start of the step.
        """
        return []


class AdoptIfAgreeing(UpdateRule):

    def __init__(self, variable: str, probe: str):
        """Creates the rule where an entity takes on a partner's value only when its answer agrees with it.

        Args:
            variable: The state variable that can change.
            probe: The probe whose value is compared with the partners' values.
        """
        self.variable = variable
        self.probe = probe

    def apply(self, results: list[ProbeResult], context: StepContext) -> list[StateChange]:
        """Adopts a partner's start-of-step value when the entity's measured value matches it."""
        changes = []
        for result in results:
            if result.probe != self.probe or result.value is None:
                continue
            partner_values = {partner.state.get(self.variable) for partner in result.partners()}
            current = result.entity.state.get(self.variable)
            if result.value in partner_values and result.value != current:
                changes.append(StateChange(result.entity, self.variable, result.value, f"probe:{self.probe}"))
        return changes


def commit_changes(changes: list[StateChange], context: StepContext) -> None:
    """Applies state changes in order and logs each one that actually changes a value."""
    for change in changes:
        old = change.entity.state.get(change.variable)
        if old == change.new:
            continue
        change.entity.state[change.variable] = change.new
        context.log.emit(
            StateChanged,
            actor=change.entity.id,
            variable=change.variable,
            old=old,
            new=change.new,
            cause=change.cause,
        )


def change(entity: Entity, variable: str, value: Any, cause: str, context: StepContext) -> None:
    """Changes one state variable right away and logs it; for code-first rules that act immediately."""
    commit_changes([StateChange(entity, variable, value, cause)], context)
