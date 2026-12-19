import re
from dataclasses import dataclass, field
from typing import Any, Literal

from terrarium.context import StepContext
from terrarium.entity import ActionSpec, Entity
from terrarium.events import SceneEnded, SceneStarted, TurnPassed, Utterance


QUOTES = "\"'“”‘’"
WORD = re.compile(r"[a-z0-9']+")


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


PASS = "PASS"


def word_runs(text: str) -> set[tuple[str, ...]]:
    """Returns every run of three consecutive words in a text, lowercased and without punctuation."""
    words = WORD.findall(text.lower().replace("’", "'"))
    return {tuple(words[i:i + 3]) for i in range(len(words) - 2)}


def copied_line(text: str, earlier: list[str], threshold: float = 0.5) -> str | None:
    """Finds an earlier line that a reply mostly copies.

    A reply copies a line when at least `threshold` of its three-word runs also appear in
    that line. Replies shorter than five words are never counted as copies, so short
    agreements like "I agree with Alpha." pass.

    Args:
        text: The reply.
        earlier: Lines already said.
        threshold: The share of the reply's word runs that must match.

    Returns:
        The first earlier line the reply copies, or None.
    """
    runs = word_runs(text)
    if len(runs) < 3:
        return None
    for line in earlier:
        if len(runs & word_runs(line)) / len(runs) >= threshold:
            return line
    return None


def keep_text(text: str) -> str:
    """Returns a reply unchanged, accepting an empty one, for turns where silence is allowed."""
    return text


def is_pass(text: str) -> bool:
    """Returns whether a reply means the speaker passes: empty, or only the word PASS."""
    return text.strip().strip(QUOTES + " .!*[]()").upper() in ("", PASS)


class Conversations:

    def __init__(
        self,
        turns_per_participant: int = 1,
        call_to_action: str = "What do you say? Reply with only your words, in one to three sentences.",
        max_tokens: int = 200,
        kind: str = "conversation",
        memory: str = "I talked with {others}.",
        visibility: Literal["public", "private"] = "public",
        order: Literal["fixed", "random"] = "fixed",
        allow_pass: bool = False,
        rounds: int | None = None,
        end_when_all_pass: bool = False,
        pass_instruction: str = "If you have nothing useful to add right now, reply with only PASS.",
        avoid_repeats: bool = True,
        rounds_before_pass: int = 0,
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
            order: "fixed" to speak in group order, or "random" for a seeded shuffle of the
                speaking order in each scene.
            allow_pass: Let a speaker stay silent by replying PASS or nothing. Passed turns are
                logged as turn_passed events, not utterances.
            rounds: How many times around the group; overrides turns_per_participant, which
                means the same thing, when given.
            end_when_all_pass: End a scene early after a round in which every speaker passed.
            pass_instruction: Added to the call to action when passing is allowed.
            avoid_repeats: Ask a speaker once more when their reply mostly copies a line already
                said in this step's scenes, telling them which line. A second copy is kept.
            rounds_before_pass: How many rounds everyone must speak in before passing is
                allowed, such as 1 for a stand-up where each person reports once.
        """
        self.turns_per_participant = rounds if rounds is not None else turns_per_participant
        self.rounds = self.turns_per_participant
        self.call_to_action = call_to_action
        self.max_tokens = max_tokens
        self.kind = kind
        self.memory = memory
        self.visibility = visibility
        self.order = order
        self.allow_pass = allow_pass
        self.end_when_all_pass = end_when_all_pass
        self.pass_instruction = pass_instruction
        self.avoid_repeats = avoid_repeats
        self.rounds_before_pass = rounds_before_pass

    def run(self, groups: list[list[Entity]], context: StepContext) -> list[Scene]:
        """Runs one scene per group, advancing all scenes turn by turn so their model calls batch.

        Participants speak in group order, or in a seeded random order per scene. When
        passing is allowed, a scene whose speakers all passed in a round can end early.
        When repeats are avoided, a speaker whose reply copies a line already said this step
        is asked once more. After every scene ends, each participant observes a summary of
        it, which their memory commits at the end of the step.

        Args:
            groups: The groups that met this step.
            context: The step's scheduler, log and random streams.

        Returns:
            The finished scenes.
        """
        scenes = [Scene(context.next_scene_id(), group) for group in groups]
        speakers: dict[str, list[Entity]] = {}
        for scene in scenes:
            context.log.emit(
                SceneStarted,
                scene_id=scene.id,
                kind=self.kind,
                visibility=self.visibility,
                targets=[e.id for e in scene.participants],
            )
            speakers[scene.id] = list(scene.participants)
            if self.order == "random":
                context.streams.get("conversations", scene.id).shuffle(speakers[scene.id])
        longest = max((len(scene.participants) for scene in scenes), default=0)
        open_scenes = list(scenes)
        for turn in range(self.rounds):
            spoke: set[str] = set()
            can_pass = self.allow_pass and turn >= self.rounds_before_pass
            for position in range(longest):
                speaking = [scene for scene in open_scenes if position < len(scene.participants)]
                routines = {
                    speakers[scene.id][position].id: speakers[scene.id][position].act(
                        self.spec(scene, speakers[scene.id][position], can_pass=can_pass)
                    )
                    for scene in speaking
                }
                replies = context.scheduler.run(routines)
                if self.avoid_repeats:
                    chosen = {scene.id: speakers[scene.id][position] for scene in speaking}
                    replies = self.retry_repeats(speaking, chosen, replies, scenes, context, can_pass)
                for scene in speaking:
                    speaker = speakers[scene.id][position]
                    reply = str(replies[speaker.id])
                    slot = turn * len(scene.participants) + position
                    others = [e.id for e in scene.participants if e is not speaker]
                    if can_pass and is_pass(reply):
                        context.log.emit(TurnPassed, actor=speaker.id, targets=others, scene_id=scene.id, turn=slot)
                        continue
                    text = clean_speech(reply)
                    scene.lines.append((speaker, text))
                    spoke.add(scene.id)
                    context.log.emit(Utterance, actor=speaker.id, targets=others, scene_id=scene.id, turn=slot, text=text)
            if self.end_when_all_pass:
                open_scenes = [scene for scene in open_scenes if scene.id in spoke]
        for scene in scenes:
            context.log.emit(SceneEnded, scene_id=scene.id, turns=len(scene.lines), targets=[e.id for e in scene.participants])
            for entity in scene.participants:
                others = ", ".join(e.name for e in scene.participants if e is not entity)
                lines = " | ".join(f"{speaker.name}: '{text}'" for speaker, text in scene.lines)
                entity.observe(f"[step {context.t + 1}] {self.memory.format(others=others)} {lines}", self.kind)
        return scenes

    def retry_repeats(
        self,
        speaking: list[Scene],
        chosen: dict[str, Entity],
        replies: dict[str, Any],
        scenes: list[Scene],
        context: StepContext,
        can_pass: bool,
    ) -> dict[str, Any]:
        """Asks again, in one batch, every speaker whose reply copies a line already said this step.

        Replies are checked in scene order against every line said so far in this step's
        scenes and against the replies accepted before them in this turn. Passes are not checked.

        Args:
            speaking: The scenes taking this turn.
            chosen: The speaker of each scene, by scene id.
            replies: Each speaker's reply, by entity id.
            scenes: Every scene of the step.
            context: The step's scheduler.
            can_pass: Whether speakers may pass this turn.

        Returns:
            The replies, with each copied one replaced by the speaker's second answer.
        """
        said = [text for scene in scenes for _, text in scene.lines]
        retries = {}
        for scene in speaking:
            speaker = chosen[scene.id]
            reply = str(replies[speaker.id])
            if can_pass and is_pass(reply):
                continue
            text = clean_speech(reply)
            copied = copied_line(text, said)
            if copied is None:
                said.append(text)
            else:
                retries[speaker.id] = speaker.act(self.spec(scene, speaker, copied, can_pass))
        if not retries:
            return replies
        return {**replies, **context.scheduler.run(retries)}

    def spec(self, scene: Scene, speaker: Entity, copied: str | None = None, can_pass: bool | None = None) -> ActionSpec:
        """Builds the decision for a speaker's turn from the scene so far.

        Args:
            scene: The scene the speaker is in.
            speaker: Who is speaking.
            copied: A line the speaker's last reply copied, to warn them off when asking again.
            can_pass: Whether the speaker may pass; whenever passing is allowed by default.

        Returns:
            The decision.
        """
        others = ", ".join(e.name for e in scene.participants if e is not speaker)
        if scene.lines:
            situation = f"You are talking with {others}. The conversation so far:\n{scene.transcript()}"
        else:
            situation = f"You run into {others}. Start a conversation."
        if copied:
            situation += f'\n\nThis was already said: "{copied}" Do not repeat it. Say something new, in your own words.'
        if not (self.allow_pass if can_pass is None else can_pass):
            return ActionSpec(self.call_to_action, situation=situation, purpose="speak", max_tokens=self.max_tokens)
        return ActionSpec(
            f"{self.call_to_action} {self.pass_instruction}",
            situation=situation,
            purpose="speak",
            max_tokens=self.max_tokens,
            parse=keep_text,
            decline=PASS,
        )
