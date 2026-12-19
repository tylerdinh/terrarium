import inspect
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal, TypeVar

from terrarium.events import EntitySpec, Event
from terrarium.log import EventLog
from terrarium.requests import Choose, Generate, Message, Routine, Score, ask


@dataclass
class ActionSpec:
    call_to_action: str
    kind: Literal["free", "choice", "yes_no", "number"] = "free"
    options: list[str] = field(default_factory=list)
    situation: str = ""
    purpose: str = "act"
    max_tokens: int = 200
    low: int = 1
    high: int = 5
    parse: Callable[[str], Any] | None = None
    fallback: Any = ""
    json_schema: dict[str, Any] | None = None
    decline: str | None = None


class Component:
    label = ""

    def bind(self, entity: "Entity") -> None:
        """Attaches the component to the entity that owns it."""
        self.entity = entity

    def pre_act(self, spec: ActionSpec) -> str | Routine:
        """Contributes context to a decision.

        Cheap components return a string directly. Components that need the model
        return a routine that yields requests and returns the string.

        Args:
            spec: The decision being made.

        Returns:
            Context text, or an empty string to contribute nothing.
        """
        return ""

    def post_act(self, spec: ActionSpec, action: Any) -> None:
        """Reacts to the decision the entity just made."""

    def observe(self, observation: str, kind: str = "observation") -> None:
        """Receives an observation; changes must be buffered until update.

        Args:
            observation: What the entity perceived, as text.
            kind: What sort of observation it is, such as "observation" or "conversation".
        """

    def update(self) -> None | Routine:
        """Commits buffered changes at the end of the step.

        Components that need the model at commit time, for example to score or embed
        new memories, return a routine that yields requests.
        """

    def get_state(self) -> dict[str, Any]:
        """Returns the component's state for snapshots."""
        return {}

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores the component's state from a snapshot."""


C = TypeVar("C", bound=Component)


class Decider(Component):

    def decide(self, contexts: list[tuple[str, str]], spec: ActionSpec) -> Routine:
        """Makes the decision from the components' contexts.

        Args:
            contexts: Pairs of component label and context text, in component order.
            spec: The decision being made.

        Returns:
            A routine that returns the action.
        """
        raise NotImplementedError


class PromptDecider(Decider):

    def __init__(self, preamble: str = "You are {name}. Stay in character and speak only as yourself."):
        """Creates the default decider, which asks the model with one system and one user message.

        Args:
            preamble: First line of the system message; {name} is replaced by the entity's name.
        """
        self.preamble = preamble

    def messages(self, contexts: list[tuple[str, str]], spec: ActionSpec) -> list[Message]:
        """Builds the chat messages for a decision."""
        sections = [self.preamble.format(name=self.entity.name)]
        sections += [f"{label}:\n{text}" if label else text for label, text in contexts]
        user = "\n\n".join(part for part in (spec.situation, spec.call_to_action) if part)
        return [{"role": "system", "content": "\n\n".join(sections)}, {"role": "user", "content": user}]

    def decide(self, contexts: list[tuple[str, str]], spec: ActionSpec) -> Routine:
        """Asks the model for a free reply, a choice, a yes/no answer or a number, depending on the spec.

        A free reply uses the spec's parser, fallback and reply hints, so a decision can
        ask for JSON arguments or allow the speaker to decline.
        """
        messages = self.messages(contexts, spec)
        if spec.kind == "free":
            return (
                yield from ask(
                    Generate(
                        messages,
                        spec.purpose,
                        spec.max_tokens,
                        parse=spec.parse,
                        fallback=spec.fallback,
                        json_schema=spec.json_schema,
                        decline=spec.decline,
                    )
                )
            )
        if spec.kind == "choice":
            return (yield from ask(Choose(messages, spec.options, spec.purpose)))
        if spec.kind == "yes_no":
            return (yield from ask(Choose(messages, ["YES", "NO"], spec.purpose)))
        return (yield from ask(Score(messages, spec.low, spec.high, spec.purpose)))


class Entity:

    def __init__(
        self,
        id: str,
        name: str,
        components: list[Component],
        decider: Decider | None = None,
        persona: dict[str, Any] | None = None,
        state: dict[str, Any] | None = None,
    ):
        """Creates an entity from components and exactly one deciding component.

        Args:
            id: Stable identifier used in the log.
            name: Display name used in prompts.
            components: Context components, consulted in this order before every decision.
            decider: The component that makes decisions; a PromptDecider by default.
            persona: Descriptive attributes recorded in the log.
            state: Named state variables.
        """
        self.id = id
        self.name = name
        self.log: EventLog | None = None
        self.persona = persona or {}
        self.state = state or {}
        self.active = True
        self.components = list(components)
        self.decider = decider or PromptDecider()
        for component in [*self.components, self.decider]:
            component.bind(self)

    def component(self, component_type: type[C]) -> C:
        """Returns the entity's first component of a type.

        Raises:
            KeyError: If the entity has no component of that type.
        """
        for component in self.components:
            if isinstance(component, component_type):
                return component
        raise KeyError(f"{self.id} has no {component_type.__name__}")

    def observe(self, observation: str, kind: str = "observation") -> None:
        """Passes an observation to every component."""
        for component in self.components:
            component.observe(observation, kind)

    def record(self, event_type: type[Event], **fields: Any) -> None:
        """Logs an event on the entity's behalf, when the entity is part of a logged run."""
        if self.log is not None:
            self.log.emit(event_type, actor=self.id, **fields)

    def act(self, spec: ActionSpec) -> Routine:
        """Runs one decision: gather context, decide, then let components react.

        Args:
            spec: The decision to make.

        Returns:
            A routine that returns the action.
        """
        contexts: list[tuple[str, str]] = []
        for component in self.components:
            produced = component.pre_act(spec)
            text = (yield from produced) if inspect.isgenerator(produced) else produced
            if text:
                contexts.append((component.label, text))
        action = yield from self.decider.decide(contexts, spec)
        for component in self.components:
            component.post_act(spec, action)
        return action

    def update(self) -> Routine:
        """Commits every component's buffered changes, in component order.

        Returns:
            A routine, so components can make model calls while committing.
        """
        for component in self.components:
            produced = component.update()
            if inspect.isgenerator(produced):
                yield from produced

    def get_state(self) -> dict[str, Any]:
        """Returns the entity's state variables, activity and every component's state, for snapshots."""
        return {
            "state": dict(self.state),
            "active": self.active,
            "components": [component.get_state() for component in self.components],
            "decider": self.decider.get_state(),
        }

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores the entity from a snapshot taken from an entity built the same way."""
        self.state = dict(state["state"])
        self.active = state["active"]
        for component, component_state in zip(self.components, state["components"], strict=True):
            component.set_state(component_state)
        self.decider.set_state(state["decider"])

    def describe(self) -> EntitySpec:
        """Returns the entity's description for the log."""
        return EntitySpec(id=self.id, name=self.name, persona=self.persona, state=self.state)
