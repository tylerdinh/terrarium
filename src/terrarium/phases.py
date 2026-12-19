from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from terrarium.context import StepContext
from terrarium.conversations import Conversations, Scene
from terrarium.entity import ActionSpec, Entity
from terrarium.events import Encounter
from terrarium.state import ProbeResult

if TYPE_CHECKING:
    from terrarium.game_master import GameMaster


@dataclass
class StepRecord:
    entities: list[Entity]
    taking_part: list[Entity]
    scenes: list[Scene] = field(default_factory=list)
    results: list[ProbeResult] = field(default_factory=list)
    notes: dict[str, Any] = field(default_factory=dict)


class Phase:
    name = "phase"

    def __init__(
        self,
        announce: bool = False,
        commit: bool = False,
        name: str | None = None,
        when: Callable[[StepContext], bool] | None = None,
    ):
        """Creates one stage of a step.

        Args:
            announce: Log a phase_started event, so the viewer can group the step's activity by phase.
            commit: Commit memories and pending state changes when the phase ends, so later
                phases in the same step see its results.
            name: Overrides the phase's display name.
            when: Decides from the step context whether the phase runs this step, such as
                only at 9:00 on the clock; it runs every step by default.
        """
        self.announce = announce
        self.commit = commit
        self.when = when
        if name is not None:
            self.name = name

    def due(self, context: StepContext) -> bool:
        """Returns whether the phase runs in the current step."""
        return self.when is None or self.when(context)

    def run(self, gm: GameMaster, step: StepRecord, context: StepContext) -> None:
        """Does the phase's work. Phases read and add to the step record, and use the scheduler for model calls."""

    def get_state(self) -> dict[str, Any]:
        """Returns the phase's changing state, for snapshots."""
        return {}

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores the phase's changing state from a snapshot."""


class Move(Phase):
    name = "move"

    def run(self, gm: GameMaster, step: StepRecord, context: StepContext) -> None:
        """Lets the entities taking part move in the space."""
        gm.space.move(step.taking_part, context)


class Meet(Phase):
    name = "talk"

    def __init__(self, conversations: Conversations | None = None, **options: Any):
        """Creates the phase where entities the space brings together hold conversations.

        Args:
            conversations: The conversation protocol; the Game Master's by default.
            **options: Phase options: announce, commit, name, when.
        """
        super().__init__(**options)
        self.conversations = conversations

    def run(self, gm: GameMaster, step: StepRecord, context: StepContext) -> None:
        """Finds encounters, logs them, and runs a scene for each."""
        groups = gm.space.encounters(step.taking_part, context)
        for group in groups:
            context.log.emit(Encounter, targets=[entity.id for entity in group], distance=gm.space.distance(group))
        step.scenes.extend((self.conversations or gm.conversations).run(groups, context))


class Act(Phase):
    name = "act"

    def run(self, gm: GameMaster, step: StepRecord, context: StepContext) -> None:
        """Lets entities state free actions, resolved by the Game Master's resolver."""
        if gm.actions is not None:
            gm.actions.run(step.taking_part, context)


class Measure(Phase):
    name = "measure"

    def run(self, gm: GameMaster, step: StepRecord, context: StepContext) -> None:
        """Asks the probes and turns their results into pending state changes."""
        for probe in gm.probes:
            step.results.extend(probe.run(step.scenes, step.taking_part, context))
        for rule in gm.update_rules:
            gm.pending.extend(rule.apply(step.results, context))


class Rules(Phase):
    name = "rules"

    def __init__(self, run: Callable[[GameMaster, StepRecord, StepContext], None], **options: Any):
        """Wraps scenario code as a phase, for code-first rules such as a game's storyteller.

        The function gets the Game Master, the step record and the step context. It can read
        and change entity state, deliver private observations, log events, and ask the model
        through the scheduler. Pending state changes it adds apply when the phase commits.

        Args:
            run: The rule code.
            **options: Phase options: announce, commit, name, when.
        """
        super().__init__(**options)
        self.rule = run

    def run(self, gm: GameMaster, step: StepRecord, context: StepContext) -> None:
        """Runs the wrapped rule code."""
        self.rule(gm, step, context)


class Whisper(Phase):
    name = "whisper"

    def __init__(
        self,
        rounds: int = 1,
        turns_per_participant: int = 1,
        reveal_pairs: bool = False,
        call_to_action: str = "Is there someone you want to talk to privately right now? Choose one person, or nobody.",
        nobody: str = "nobody",
        eligible: Callable[[Entity], bool] | None = None,
        **options: Any,
    ):
        """Creates the phase where entities pick someone to talk to privately.

        Every eligible entity chooses a whisper partner, all in one batch. Requests are
        granted in a seeded order, and each entity is in at most one whisper per round.
        Only the two participants remember a whisper.

        Args:
            rounds: How many rounds of whispering happen in the phase.
            turns_per_participant: How many times each participant speaks in a whisper.
            reveal_pairs: Whether everyone else learns who whispered with whom. Off by default,
                because seeing pairs can reveal teams in hidden-role games.
            call_to_action: The question each entity answers when choosing a partner.
            nobody: The option for choosing no one.
            eligible: Decides who may whisper; every active entity taking part by default.
            **options: Phase options: announce, commit, name, when.
        """
        super().__init__(**options)
        self.rounds = rounds
        self.reveal_pairs = reveal_pairs
        self.call_to_action = call_to_action
        self.nobody = nobody
        self.eligible = eligible or (lambda entity: entity.active)
        self.conversations = Conversations(
            turns_per_participant=turns_per_participant,
            kind="whisper",
            memory="I whispered privately with {others}.",
            visibility="private",
        )

    def run(self, gm: GameMaster, step: StepRecord, context: StepContext) -> None:
        """Runs every whisper round: choose partners, pair up, talk privately, and optionally reveal the pairs."""
        for round_index in range(self.rounds):
            people = [entity for entity in step.taking_part if self.eligible(entity)]
            by_name = {entity.name: entity for entity in people}
            routines = {}
            for entity in people:
                options = [self.nobody] + [other.name for other in people if other is not entity]
                if len(options) > 1:
                    spec = ActionSpec(self.call_to_action, kind="choice", options=options, purpose="whisper:choose")
                    routines[entity.id] = entity.act(spec)
            choices = context.scheduler.run(routines)
            order = [entity for entity in people if entity.id in choices]
            context.streams.get("whisper", round_index).shuffle(order)
            taken: set[str] = set()
            groups = []
            for entity in order:
                partner = by_name.get(str(choices[entity.id]))
                if partner is None or entity.id in taken or partner.id in taken:
                    continue
                taken.update((entity.id, partner.id))
                groups.append(sorted([entity, partner], key=lambda member: member.id))
            for group in groups:
                context.log.emit(Encounter, targets=[member.id for member in group], distance=0)
            scenes = self.conversations.run(groups, context)
            step.scenes.extend(scenes)
            if self.reveal_pairs:
                for scene in scenes:
                    names = " and ".join(member.name for member in scene.participants)
                    for other in people:
                        if other not in scene.participants:
                            other.observe(f"[step {context.t + 1}] {names} whispered privately.", "observation")
