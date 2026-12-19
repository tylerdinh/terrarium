from dataclasses import dataclass, field
from typing import Literal

from terrarium.context import StepContext
from terrarium.entity import ActionSpec, Entity
from terrarium.events import SceneEnded, SceneStarted, Utterance


QUOTES = "\"'“”‘’"


def clean_speech(text: str) -> str:
    """Strips stage directions like `I say,` and wrapping quotes that models add around spoken lines."""
    cleaned = text.strip()
    for prefix in ("I say,", "I say:", "I'd say,"):
        if cleaned.lower().startswith(prefix.lower()):
            cleaned = cleaned[len(prefix):].strip()
    if len(cleaned) >= 2 and cleaned[0] in QUOTES and cleaned[-1] in QUOTES:
        cleaned = cleaned[1:-1].strip()
    return cleaned or text.strip()


@dataclass
class Scene:
    id: str
    participants: list[Entity]
    lines: list[tuple[Entity, str]] = field(default_factory=list)

    def transcript(self) -> str:
        """Returns the conversation so far, one line per utterance."""
        return "\n".join(f"{speaker.name}: {text}" for speaker, text in self.lines)


class Conversations:

    def __init__(
        self,
        turns_per_participant: int = 1,
        call_to_action: str = "What do you say? Reply with only your words, in one to three sentences.",
        max_tokens: int = 200,
        kind: str = "conversation",
        memory: str = "I talked with {others}.",
        visibility: Literal["public", "private"] = "public",
    ):
        """Creates the protocol that runs conversation scenes among the groups that meet.

        Args:
            turns_per_participant: How many times each participant speaks in a scene.
            call_to_action: The question each speaker answers on their turn.
            max_tokens: Longest reply per turn.
            kind: The scene kind recorded in the log, such as "conversation" or "whisper".
            memory: How participants remember the scene; {others} becomes the other names.
            visibility: Whether the scene is public, so others may learn of it, or private to
                its participants. Scenes are public unless marked private.
        """
        self.turns_per_participant = turns_per_participant
        self.call_to_action = call_to_action
        self.max_tokens = max_tokens
        self.kind = kind
        self.memory = memory
        self.visibility = visibility

    def run(self, groups: list[list[Entity]], context: StepContext) -> list[Scene]:
        """Runs one scene per group, advancing all scenes turn by turn so their model calls batch.

        Participants speak in group order. After every scene ends, each participant
        observes a summary of it, which their memory commits at the end of the step.

        Args:
            groups: The groups that met this step.
            context: The step's scheduler, log and random streams.

        Returns:
            The finished scenes.
        """
        scenes = [Scene(context.next_scene_id(), group) for group in groups]
        for scene in scenes:
            context.log.emit(
                SceneStarted,
                scene_id=scene.id,
                kind=self.kind,
                visibility=self.visibility,
                targets=[e.id for e in scene.participants],
            )
        longest = max((len(scene.participants) for scene in scenes), default=0)
        for turn in range(self.turns_per_participant):
            for position in range(longest):
                speaking = [scene for scene in scenes if position < len(scene.participants)]
                routines = {
                    scene.participants[position].id: scene.participants[position].act(self.spec(scene, scene.participants[position]))
                    for scene in speaking
                }
                replies = context.scheduler.run(routines)
                for scene in speaking:
                    speaker = scene.participants[position]
                    text = clean_speech(str(replies[speaker.id]))
                    scene.lines.append((speaker, text))
                    context.log.emit(
                        Utterance,
                        actor=speaker.id,
                        targets=[e.id for e in scene.participants if e is not speaker],
                        scene_id=scene.id,
                        turn=turn * len(scene.participants) + position,
                        text=text,
                    )
        for scene in scenes:
            context.log.emit(SceneEnded, scene_id=scene.id, turns=len(scene.lines), targets=[e.id for e in scene.participants])
            for entity in scene.participants:
                others = ", ".join(e.name for e in scene.participants if e is not entity)
                lines = " | ".join(f"{speaker.name}: '{text}'" for speaker, text in scene.lines)
                entity.observe(f"[step {context.t + 1}] {self.memory.format(others=others)} {lines}", self.kind)
        return scenes

    def spec(self, scene: Scene, speaker: Entity) -> ActionSpec:
        """Builds the decision for a speaker's turn from the scene so far."""
        others = ", ".join(e.name for e in scene.participants if e is not speaker)
        if scene.lines:
            situation = f"You are talking with {others}. The conversation so far:\n{scene.transcript()}"
        else:
            situation = f"You run into {others}. Start a conversation."
        return ActionSpec(self.call_to_action, situation=situation, purpose="speak", max_tokens=self.max_tokens)
