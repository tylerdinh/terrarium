from __future__ import annotations

import json
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Literal

from pydantic import BaseModel, ConfigDict

from terrarium.context import StepContext
from terrarium.entity import ActionSpec, Entity
from terrarium.events import ToolCalled
from terrarium.phases import Phase, StepRecord

if TYPE_CHECKING:
    from terrarium.game_master import GameMaster


class NoArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ToolError(Exception):
    pass


def read_json_object(text: str) -> dict[str, Any]:
    """Reads the JSON object in a model reply, ignoring code fences and text around it.

    Raises:
        ValueError: If the reply holds no JSON object.
    """
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in the reply")
    value = json.loads(text[start:end + 1])
    if not isinstance(value, dict):
        raise ValueError("the reply is not a JSON object")
    return value


class Tool:
    name = ""
    description = ""
    arguments: type[BaseModel] = NoArguments
    public = False
    repeat = True
    _run: Callable[[Entity, Any, StepContext], str] | None = None
    _available: Callable[[Entity], bool] | None = None

    def __init__(
        self,
        name: str | None = None,
        description: str | None = None,
        arguments: type[BaseModel] | None = None,
        run: Callable[[Entity, Any, StepContext], str] | None = None,
        public: bool | None = None,
        available: Callable[[Entity], bool] | None = None,
        repeat: bool | None = None,
    ):
        """Creates a typed action an entity can take in the world, executed by code.

        Define a tool either by passing these arguments or by subclassing, setting the
        class attributes and overriding `run` and, optionally, `available`. A tool's code
        can change state, tell entities things, send messages or end the game through the
        step context. It raises ToolError for a call that fails in the world, such as
        claiming a task that is taken; the message becomes the result the entity sees.

        Args:
            name: The name the entity chooses, such as "claim_task".
            description: What the tool does, shown to the entity.
            arguments: A Pydantic model of the arguments; the entity writes them as JSON
                matching its schema. Tools without arguments skip that step.
            run: The code that executes a call: (entity, validated arguments, step context)
                to the result text the entity sees.
            public: Whether everyone else also learns of each call and its result.
            available: Decides which entities may use the tool; everyone by default.
            repeat: Whether the tool is offered again in the same phase after an entity used
                it. Set False for lookups, such as reading a board, whose result the entity
                already has: small models otherwise keep looking instead of acting.
        """
        if name is not None:
            self.name = name
        if description is not None:
            self.description = description
        if arguments is not None:
            self.arguments = arguments
        if public is not None:
            self.public = public
        if repeat is not None:
            self.repeat = repeat
        self._run = run
        self._available = available
        if not self.name:
            raise ValueError("a tool needs a name")

    def available(self, entity: Entity) -> bool:
        """Returns whether an entity may use the tool right now."""
        return self._available is None or self._available(entity)

    def run(self, entity: Entity, args: Any, context: StepContext) -> str:
        """Executes one call and returns the result the entity sees.

        Raises:
            ToolError: If the call fails in the world.
        """
        if self._run is None:
            raise NotImplementedError(f"tool {self.name!r} has no run function")
        return self._run(entity, args, context)

    def announcement(self, entity: Entity, args: Any, result: str) -> str:
        """Returns what everyone else learns of a call to a public tool."""
        return f"{entity.name} used {self.name}: {result}"

    def takes_arguments(self) -> bool:
        """Returns whether the tool has any arguments to write."""
        return bool(self.arguments.model_fields)

    def schema(self) -> dict[str, Any]:
        """Returns the JSON Schema of the tool's arguments."""
        return self.arguments.model_json_schema()

    def parse(self, text: str) -> dict[str, Any]:
        """Reads and validates arguments from a model reply.

        Returns:
            The validated arguments as JSON-compatible values, so they can be logged.

        Raises:
            ValueError: If the reply is not valid JSON or does not match the arguments model.
        """
        return self.arguments.model_validate(read_json_object(text)).model_dump(mode="json")

    def get_state(self) -> dict[str, Any]:
        """Returns the tool's changing state, for snapshots; tools that keep state in the world have none."""
        return {}

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores the tool's changing state from a snapshot."""


def render_arguments(arguments: dict[str, Any]) -> str:
    """Writes arguments compactly, such as `task_id=3, note="done"`."""
    return ", ".join(f"{key}={json.dumps(value, ensure_ascii=False)}" for key, value in arguments.items())


class UseTools(Phase):
    name = "tools"

    def __init__(
        self,
        tools: list[Tool],
        max_calls: int = 1,
        call_to_action: str | None = None,
        done: str = "done",
        order: Literal["fixed", "random"] = "fixed",
        eligible: Callable[[Entity], bool] | None = None,
        max_tokens: int = 200,
        **options: Any,
    ):
        """Creates the phase where entities use typed tools.

        In each round, every eligible entity chooses a tool or done, all in one batch,
        then writes the chosen tool's arguments as JSON, again in one batch. Arguments are
        validated against the tool's model; a reply that stays invalid after the
        scheduler's retries skips the call. Calls then run one at a time in a fixed or
        seeded random order, so a later call sees the effects of earlier ones. Each entity
        observes its own results privately; public tools also tell everyone else. An entity
        that chooses done is finished for the phase. A tool that doesn't repeat is not offered
        again to an entity that used it this phase.

        The done option is listed last and the default question asks what makes progress on
        the entity's goal: with an 8B model, offering "nothing" first led to doing nothing in
        20 of 32 first choices, and this wording in none.

        Args:
            tools: The tools on offer.
            max_calls: Most tool calls per entity in the phase.
            call_to_action: The question each entity answers when choosing a tool; by default
                it asks what makes progress on their goal.
            done: The option for using no more tools this phase.
            order: "fixed" to run calls in entity order, or "random" for a seeded order each round.
            eligible: Decides who may use tools; every active entity taking part by default.
            max_tokens: Longest reply when writing arguments.
            **options: Phase options: announce, commit, name, when.
        """
        super().__init__(**options)
        names = [tool.name for tool in tools]
        if len(set(names)) != len(names) or done in names:
            raise ValueError("tool names must be unique and differ from the done option")
        self.tools = list(tools)
        self.max_calls = max_calls
        self.call_to_action = call_to_action or (
            f"Which tool do you use next to make progress on your goal? "
            f"Choose {done} only when you have nothing left to do with your tools right now."
        )
        self.done = done
        self.order = order
        self.eligible = eligible or (lambda entity: entity.active)
        self.max_tokens = max_tokens

    def run(self, gm: GameMaster, step: StepRecord, context: StepContext) -> None:
        """Runs every round: choose tools, write arguments, then execute the calls in order."""
        results: dict[str, list[str]] = {}
        used: dict[str, set[str]] = {}
        finished: set[str] = set()
        by_name = {tool.name: tool for tool in self.tools}
        for round_index in range(self.max_calls):
            menus = {
                entity.id: [
                    tool
                    for tool in self.tools
                    if tool.available(entity) and (tool.repeat or tool.name not in used.get(entity.id, set()))
                ]
                for entity in step.taking_part
                if entity.id not in finished and self.eligible(entity)
            }
            people = [entity for entity in step.taking_part if menus.get(entity.id)]
            if not people:
                break
            choices = context.scheduler.run(
                {entity.id: entity.act(self.choice_spec(menus[entity.id], results.get(entity.id, []))) for entity in people}
            )
            calls = []
            for entity in people:
                tool = by_name.get(str(choices[entity.id]))
                if tool is None:
                    finished.add(entity.id)
                else:
                    calls.append((entity, tool))
                    used.setdefault(entity.id, set()).add(tool.name)
            if not calls:
                break
            written = context.scheduler.run(
                {
                    entity.id: entity.act(self.arguments_spec(tool, results.get(entity.id, [])))
                    for entity, tool in calls
                    if tool.takes_arguments()
                }
            )
            if self.order == "random":
                context.streams.get("tools", self.name, context.t, round_index).shuffle(calls)
            for entity, tool in calls:
                arguments = written.get(entity.id, {}) if tool.takes_arguments() else {}
                result = self.call(entity, tool, arguments, context, step.entities)
                results.setdefault(entity.id, []).append(f"{tool.name}: {result}")

    def call(
        self,
        entity: Entity,
        tool: Tool,
        arguments: dict[str, Any] | None,
        context: StepContext,
        audience: list[Entity],
    ) -> str:
        """Executes one tool call, logs it, and delivers its result.

        Args:
            entity: Who calls the tool.
            tool: The tool.
            arguments: The validated arguments, or None when the entity never wrote valid ones.
            context: The step context.
            audience: Everyone in the world; the active ones learn of successful public calls.

        Returns:
            The result text the entity sees.
        """
        ok = False
        parsed = None
        if arguments is None:
            result = "The arguments were not valid JSON for this tool, so nothing happened."
            arguments = {}
        elif not tool.available(entity):
            result = "You can't use this tool right now."
        else:
            parsed = tool.arguments.model_validate(arguments)
            try:
                result = tool.run(entity, parsed, context)
                ok = True
            except ToolError as error:
                result = str(error)
        public = tool.public and ok
        context.log.emit(
            ToolCalled,
            actor=entity.id,
            tool=tool.name,
            arguments=arguments,
            result=result,
            ok=ok,
            visibility="public" if public else "private",
        )
        shown = f"({render_arguments(arguments)})" if arguments else ""
        entity.observe(f"[step {context.t + 1}] I used {tool.name}{shown}. Result: {result}", "tool")
        if public:
            announcement = tool.announcement(entity, parsed, result)
            for other in audience:
                if other is not entity and other.active:
                    other.observe(f"[step {context.t + 1}] {announcement}", "observation")
        return result

    def choice_spec(self, tools: list[Tool], earlier: list[str]) -> ActionSpec:
        """Builds the decision that picks a tool, listing the tools and this phase's earlier results."""
        listing = "\n".join(f"- {tool.name}: {tool.description}" for tool in tools)
        situation = f"Tools you can use:\n{listing}"
        if earlier:
            situation += "\n\nWhat your tools returned so far:\n" + "\n".join(f"- {line}" for line in earlier)
        return ActionSpec(
            self.call_to_action,
            kind="choice",
            options=[tool.name for tool in tools] + [self.done],
            situation=situation,
            purpose="tool:choose",
        )

    def arguments_spec(self, tool: Tool, earlier: list[str]) -> ActionSpec:
        """Builds the decision that writes a tool's arguments as JSON."""
        schema = tool.schema()
        situation = f"You chose to use {tool.name}: {tool.description}"
        if earlier:
            situation += "\n\nWhat your tools returned so far:\n" + "\n".join(f"- {line}" for line in earlier)
        return ActionSpec(
            "Write the arguments as one JSON object that matches this JSON Schema. Reply with only the JSON object.\n"
            + json.dumps(schema, ensure_ascii=False),
            situation=situation,
            purpose=f"tool:{tool.name}",
            max_tokens=self.max_tokens,
            parse=tool.parse,
            fallback=None,
            json_schema=schema,
        )

    def get_state(self) -> dict[str, Any]:
        """Returns every tool's changing state."""
        return {"tools": {tool.name: tool.get_state() for tool in self.tools}}

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores every tool's changing state."""
        for tool in self.tools:
            tool.set_state(state.get("tools", {}).get(tool.name, {}))

