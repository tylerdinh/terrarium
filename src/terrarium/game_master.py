from terrarium.actions import FreeActions
from terrarium.context import StepContext
from terrarium.conversations import Conversations
from terrarium.entity import Entity
from terrarium.events import Encounter
from terrarium.interventions import Intervention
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
        """
        self.space = space
        self.conversations = conversations or Conversations()
        self.acting = acting or ActingPolicy()
        self.probes = probes or []
        self.update_rules = update_rules or []
        self.actions = actions
        self.interventions = interventions or []
        self.pending: list[StateChange] = []

    def start(self, entities: list[Entity], context: StepContext) -> None:
        """Places entities in the space before the first step."""
        self.space.place(entities, context)

    def step(self, entities: list[Entity], context: StepContext) -> None:
        """Runs one timestep: choose who takes part, move, meet, talk, then measure with probes."""
        taking_part = self.acting.select(entities, context)
        self.space.move(taking_part, context)
        groups = self.space.encounters(taking_part, context)
        for group in groups:
            context.log.emit(Encounter, targets=[entity.id for entity in group], distance=self.space.distance(group))
        scenes = self.conversations.run(groups, context)
        if self.actions is not None:
            self.actions.run(taking_part, context)
        results = []
        for probe in self.probes:
            results.extend(probe.run(scenes, taking_part, context))
        for rule in self.update_rules:
            self.pending.extend(rule.apply(results, context))

    def get_state(self) -> dict:
        """Returns the Game Master's changing state, taken between steps."""
        if self.pending:
            raise RuntimeError("snapshots can only be taken between steps")
        return {
            "space": self.space.get_state(),
            "resolver": self.actions.resolver.get_state() if self.actions else {},
        }

    def set_state(self, state: dict) -> None:
        """Restores the Game Master from a snapshot."""
        self.space.set_state(state["space"])
        if self.actions is not None:
            self.actions.resolver.set_state(state.get("resolver", {}))

    def commit(self, entities: list[Entity], context: StepContext) -> None:
        """Ends the step: entities commit their components, batched, then pending state changes apply."""
        context.scheduler.run({entity.id: entity.update() for entity in entities})
        commit_changes(self.pending, context)
        self.pending = []
        for intervention in self.interventions:
            if intervention.due(context.t + 1):
                intervention.apply(entities, self.space, context)
