from terrarium.actions import FreeActions
from terrarium.context import StepContext
from terrarium.conversations import Conversations
from terrarium.entity import Entity
from terrarium.events import GameEnded, PhaseStarted
from terrarium.interventions import Intervention
from terrarium.phases import Act, Measure, Meet, Move, Phase, StepRecord
from terrarium.spaces.base import Space
from terrarium.state import Probe, StateChange, UpdateRule, commit_changes


class ActingPolicy:

    def select(self, entities: list[Entity], context: StepContext) -> list[Entity]:
        """Returns the entities that take part in this step, in a fixed order."""
        return [entity for entity in entities if entity.active]


class RandomSubset(ActingPolicy):

    def __init__(self, fraction: float):
        """Creates a policy where each active entity takes part with a fixed chance.

        Args:
            fraction: Chance that an entity takes part in a step.
        """
        self.fraction = fraction

    def select(self, entities: list[Entity], context: StepContext) -> list[Entity]:
        """Returns a seeded random subset of the active entities."""
        rng = context.streams.get("acting")
        return [entity for entity in entities if entity.active and rng.random() < self.fraction]


class GameMaster:

    def __init__(
        self,
        space: Space,
        conversations: Conversations | None = None,
        acting: ActingPolicy | None = None,
        probes: list[Probe] | None = None,
        update_rules: list[UpdateRule] | None = None,
        actions: FreeActions | None = None,
        interventions: list[Intervention] | None = None,
        phases: list[Phase] | None = None,
    ):
        """Creates the Game Master from its rule components.

        Args:
            space: Decides who can meet whom and how entities move.
            conversations: Runs the scenes for each step's encounters.
            acting: Decides which entities take part in each step.
            probes: Questions that measure what entities think, asked after interactions.
            update_rules: Turn probe results into state changes, applied at the end of the step.
            actions: Lets entities act freely each step, with a resolver deciding the outcomes.
            interventions: Act on the world on a schedule, at the end of a step.
            phases: The ordered stages of every step. Defaults to move, talk, act (when
                there are actions) and measure, which is the classic step.
        """
        self.space = space
        self.conversations = conversations or Conversations()
        self.acting = acting or ActingPolicy()
        self.probes = probes or []
        self.update_rules = update_rules or []
        self.actions = actions
        self.interventions = interventions or []
        self.pending: list[StateChange] = []
        self.phases = phases if phases is not None else self.default_phases()
        self.finished = False

    def end(self, winner: str, reason: str, context: StepContext) -> None:
        """Ends the run after the current step, recording who won and why.

        Args:
            winner: The winning side, such as "good".
            reason: Why the run ended, in a sentence.
            context: The step context, for the log.
        """
        if not self.finished:
            self.finished = True
            context.log.emit(GameEnded, winner=winner, reason=reason)

    def default_phases(self) -> list[Phase]:
        """Returns the classic step: move, talk, act when there are actions, then measure."""
        phases: list[Phase] = [Move(), Meet()]
        if self.actions is not None:
            phases.append(Act())
        phases.append(Measure())
        return phases

    def start(self, entities: list[Entity], context: StepContext) -> None:
        """Places entities in the space before the first step."""
        self.space.place(entities, context)

    def step(self, entities: list[Entity], context: StepContext) -> StepRecord:
        """Runs one timestep: choose who takes part, then run every phase in order.

        A phase that commits makes its memories and state changes visible to the phases
        after it in the same step. Phases that aren't due this step are skipped.

        Returns:
            The step record the phases filled in.
        """
        record = StepRecord(entities, self.acting.select(entities, context))
        for phase in self.phases:
            if self.finished:
                break
            if not phase.due(context):
                continue
            if phase.announce:
                context.log.emit(PhaseStarted, name=phase.name)
            phase.run(self, record, context)
            if phase.commit:
                self.settle(entities, context)
        return record

    def settle(self, entities: list[Entity], context: StepContext) -> None:
        """Commits every entity's components, batched, then applies pending state changes."""
        context.scheduler.run({entity.id: entity.update() for entity in entities})
        commit_changes(self.pending, context)
        self.pending = []

    def get_state(self) -> dict:
        """Returns the Game Master's changing state, taken between steps."""
        if self.pending:
            raise RuntimeError("snapshots can only be taken between steps")
        return {
            "finished": self.finished,
            "space": self.space.get_state(),
            "resolver": self.actions.resolver.get_state() if self.actions else {},
            "phases": [phase.get_state() for phase in self.phases],
        }

    def set_state(self, state: dict) -> None:
        """Restores the Game Master from a snapshot."""
        self.space.set_state(state["space"])
        self.finished = state.get("finished", False)
        if self.actions is not None:
            self.actions.resolver.set_state(state.get("resolver", {}))
        for phase, phase_state in zip(self.phases, state.get("phases", [])):
            phase.set_state(phase_state)

    def commit(self, entities: list[Entity], context: StepContext) -> None:
        """Ends the step: commit everything, then run the interventions that are due."""
        self.settle(entities, context)
        for intervention in self.interventions:
            if intervention.due(context.t + 1):
                intervention.apply(entities, self.space, context)
