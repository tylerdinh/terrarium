from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter
from pydantic.json_schema import GenerateJsonSchema

SCHEMA_VERSION = "0.4.0"


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_serialization_defaults_required=True)


class WorldSpec(Record):
    kind: Literal["well_mixed", "grid", "network", "text"]
    layout: dict[str, Any] = Field(default_factory=dict)


class EntitySpec(Record):
    id: str
    name: str
    persona: dict[str, Any] = Field(default_factory=dict)
    state: dict[str, Any] = Field(default_factory=dict)


class ClockSpec(Record):
    start: str
    step: str


class RunHeader(Record):
    type: Literal["run_header"] = "run_header"
    schema_version: str = SCHEMA_VERSION
    run_id: str
    scenario: str
    seed: int
    steps: int
    backend: str
    config: dict[str, Any] = Field(default_factory=dict)
    world: WorldSpec
    view: dict[str, Any] = Field(default_factory=dict)
    parent: dict[str, Any] | None = None
    clock: ClockSpec | None = Field(default=None, exclude_if=lambda value: value is None)


class Event(Record):
    seq: int
    t: int
    actor: str | None = None
    targets: list[str] = Field(default_factory=list)


class StepStarted(Event):
    type: Literal["step_started"] = "step_started"


class StepEnded(Event):
    type: Literal["step_ended"] = "step_ended"


class EntitySpawned(Event):
    type: Literal["entity_spawned"] = "entity_spawned"
    entity: EntitySpec


class Placed(Event):
    type: Literal["placed"] = "placed"
    position: list[int]


class Moved(Event):
    type: Literal["moved"] = "moved"
    choice: str
    origin: list[int]
    position: list[int]
    blocked: bool


class Encounter(Event):
    type: Literal["encounter"] = "encounter"
    distance: int


class PhaseStarted(Event):
    type: Literal["phase_started"] = "phase_started"
    name: str


class SceneStarted(Event):
    type: Literal["scene_started"] = "scene_started"
    scene_id: str
    kind: str
    visibility: Literal["public", "private"] = "public"


class Utterance(Event):
    type: Literal["utterance"] = "utterance"
    scene_id: str
    turn: int
    text: str


class SceneEnded(Event):
    type: Literal["scene_ended"] = "scene_ended"
    scene_id: str
    turns: int


class TurnPassed(Event):
    type: Literal["turn_passed"] = "turn_passed"
    scene_id: str
    turn: int


class ProbeAnswered(Event):
    type: Literal["probe_answered"] = "probe_answered"
    probe: str
    answer: Any
    value: Any
    scene_id: str | None


class StateChanged(Event):
    type: Literal["state_changed"] = "state_changed"
    variable: str
    old: Any
    new: Any
    cause: str


class MemoryWritten(Event):
    type: Literal["memory_written"] = "memory_written"
    memory_id: int
    kind: str
    text: str
    importance: float
    evidence: list[int] = Field(default_factory=list)


class ActionResolved(Event):
    type: Literal["action_resolved"] = "action_resolved"
    attempt: str
    outcome: str
    resolver: str


class InterventionApplied(Event):
    type: Literal["intervention"] = "intervention"
    name: str
    detail: str


class EntityRemoved(Event):
    type: Literal["entity_removed"] = "entity_removed"
    reason: str


class Told(Event):
    type: Literal["told"] = "told"
    text: str
    source: str


class Announced(Event):
    type: Literal["announced"] = "announced"
    text: str


class ToolCalled(Event):
    type: Literal["tool_called"] = "tool_called"
    tool: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    result: str
    ok: bool
    visibility: Literal["public", "private"] = "private"


class MessageSent(Event):
    type: Literal["message_sent"] = "message_sent"
    channel: str | None = None
    sender: str
    text: str
    visibility: Literal["public", "private"] = "public"


class GameEnded(Event):
    type: Literal["game_ended"] = "game_ended"
    winner: str
    reason: str


class SnapshotTaken(Event):
    type: Literal["snapshot"] = "snapshot"
    file: str


USAGE_FIELDS = ("tokens_in", "tokens_out", "seconds", "backend")


def _usage_optional(schema: dict[str, Any]) -> None:
    """Keeps the usage fields out of a model_call's required fields, so logs written before 0.3.0 stay valid."""
    schema["required"] = [name for name in schema.get("required", []) if name not in USAGE_FIELDS]


class ModelCall(Event):
    model_config = ConfigDict(json_schema_extra=_usage_optional)

    type: Literal["model_call"] = "model_call"
    purpose: str
    kind: Literal["generate", "choose", "score", "embed"]
    messages: list[dict[str, str]] = Field(default_factory=list)
    options: list[str] = Field(default_factory=list)
    raw: Any = None
    value: Any = None
    attempts: int
    fallback: bool
    tokens_in: int | None = None
    tokens_out: int | None = None
    seconds: float | None = None
    backend: str | None = None


class RunEnded(Event):
    type: Literal["run_ended"] = "run_ended"
    steps_completed: int


AnyEvent = Annotated[
    StepStarted | StepEnded | EntitySpawned | Placed | Moved | Encounter | PhaseStarted | SceneStarted | Utterance | SceneEnded | TurnPassed | ProbeAnswered | StateChanged | MemoryWritten | ActionResolved | InterventionApplied | EntityRemoved | Told | Announced | ToolCalled | MessageSent | GameEnded | SnapshotTaken | ModelCall | RunEnded,
    Field(discriminator="type"),
]
LogRecord = Annotated[
    RunHeader | StepStarted | StepEnded | EntitySpawned | Placed | Moved | Encounter | PhaseStarted | SceneStarted | Utterance | SceneEnded | TurnPassed | ProbeAnswered | StateChanged | MemoryWritten | ActionResolved | InterventionApplied | EntityRemoved | Told | Announced | ToolCalled | MessageSent | GameEnded | SnapshotTaken | ModelCall | RunEnded,
    Field(discriminator="type"),
]
LOG_RECORD = TypeAdapter(LogRecord)


class _UntitledFields(GenerateJsonSchema):

    def field_title_should_be_set(self, schema: Any) -> bool:
        """Leaves field titles out so generated client types stay readable."""
        return False


def json_schema() -> dict[str, Any]:
    """Returns the JSON Schema that every log record conforms to."""
    schema = LOG_RECORD.json_schema(mode="serialization", schema_generator=_UntitledFields)
    schema["title"] = "TerrariumLogRecord"
    schema["$id"] = f"https://terrarium.dev/schema/{SCHEMA_VERSION}/log-record.json"
    return schema
