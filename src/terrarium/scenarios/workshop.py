from dataclasses import asdict, dataclass, field
from datetime import timedelta
from typing import Any

from pydantic import BaseModel, Field

from terrarium.clock import Clock, TimeContext
from terrarium.components import Instructions, Persona, RecentMemory
from terrarium.context import StepContext
from terrarium.conversations import Conversations
from terrarium.entity import ActionSpec, Component, Entity
from terrarium.events import MessageSent, ToolCalled, TurnPassed
from terrarium.game_master import GameMaster
from terrarium.messaging import Channel, Inbox, Messaging, Post
from terrarium.phases import Meet, Rules, StepRecord
from terrarium.rng import Streams
from terrarium.scenario import Params, Scenario, World, register
from terrarium.scenarios.common import big_five, names_for
from terrarium.spaces import Table
from terrarium.state import change
from terrarium.tools import Tool, ToolError, UseTools

ROLES = [
    "the team lead",
    "a backend engineer",
    "a frontend engineer",
    "a technical writer",
    "a designer",
    "a QA engineer",
]
STARTER_TASKS = [
    "Fix the crash when saving an empty note",
    "Write the release notes",
    "Design the new app icon",
    "Set up the download page",
    "Test sync on a slow network",
    "Update the install guide",
    "Add an export to Markdown button",
    "Review the open bug reports",
]
REQUESTS = [
    (11, "Users say search feels slow on big notebooks. Can someone look into it?", "Speed up search on large notebooks"),
    (14, "Could the release include a dark theme? Several people asked.", "Add a dark theme"),
]


class WorkshopParams(Params):
    agents: int = 4
    tasks: int = 6
    product: str = "a small open-source note-taking app"
    start: str = "2026-03-03T09:00"
    minutes_per_step: int = 60
    tool_calls: int = 2
    standup_hours: list[int] = [9, 13]
    standup_rounds: int = 2
    memory: int = 6


@dataclass
class Task:
    id: int
    title: str
    status: str = "open"
    owner: str | None = None
    owner_name: str = ""
    note: str = ""
    added_by: str = "the plan"


@dataclass
class TaskBoard:
    tasks: list[Task] = field(default_factory=list)

    def add(self, title: str, added_by: str) -> Task:
        """Adds an open task and returns it."""
        task = Task(len(self.tasks) + 1, title.strip(), added_by=added_by)
        self.tasks.append(task)
        return task

    def find(self, task_id: int) -> Task:
        """Returns a task by id.

        Raises:
            ToolError: If there is no such task.
        """
        if not 1 <= task_id <= len(self.tasks):
            raise ToolError(f"There is no task #{task_id}. The board has tasks #1 to #{len(self.tasks)}.")
        return self.tasks[task_id - 1]

    def held_by(self, entity: Entity) -> list[Task]:
        """Returns the tasks an entity has claimed and not finished."""
        return [task for task in self.tasks if task.status == "claimed" and task.owner == entity.id]

    def render(self) -> str:
        """Writes the board as one line per task."""
        lines = []
        for task in self.tasks:
            who = f", {task.owner_name}" if task.owner_name else ""
            note = f" Note: {task.note}" if task.note else ""
            lines.append(f"#{task.id} [{task.status}{who}] {task.title}.{note}")
        return "\n".join(lines) or "The board is empty."

    def get_state(self) -> dict[str, Any]:
        """Returns every task, for snapshots."""
        return {"tasks": [asdict(task) for task in self.tasks]}

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores every task."""
        self.tasks = [Task(**task) for task in state.get("tasks", [])]


class AddTask(BaseModel):
    title: str = Field(
        min_length=3,
        max_length=120,
        description="What needs doing, as a short imperative sentence.",
        examples=["Write a migration guide", "Fix the broken link on the download page", "Add keyboard shortcuts to the editor"],
    )


class ClaimTask(BaseModel):
    task_id: int = Field(ge=1, description="The number of an open task on the board.", examples=[1, 2, 3, 4, 5, 6, 7])


class FinishTask(BaseModel):
    task_id: int = Field(ge=1, description="The number of a task you have claimed.", examples=[1, 2, 3, 4, 5, 6])
    note: str = Field(
        max_length=200,
        description="One sentence on what you did.",
        examples=["Done and tested on all three platforms.", "Merged; details are in the changelog.", "Finished, but empty titles need a follow-up."],
    )


class CurrentWork(Component):
    label = "Your work"

    def __init__(self, board: TaskBoard):
        """Creates the component that reminds an entity which tasks it holds.

        Args:
            board: The team's shared task board.
        """
        self.board = board

    def pre_act(self, spec: ActionSpec) -> str:
        """Returns the tasks the entity holds, or that it holds none."""
        held = self.board.held_by(self.entity)
        if not held:
            return "You aren't working on a task right now."
        return "You are working on: " + "; ".join(f"#{task.id} {task.title}" for task in held) + "."


def board_tools(board: TaskBoard) -> list[Tool]:
    """Returns the tools that read and change the team's task board."""

    def add_task(entity: Entity, args: AddTask, context: StepContext) -> str:
        """Adds a task to the board."""
        task = board.add(args.title, entity.name)
        return f"Added task #{task.id}: {task.title}."

    def claim_task(entity: Entity, args: ClaimTask, context: StepContext) -> str:
        """Claims an open task, one at a time, and marks the entity busy."""
        task = board.find(args.task_id)
        held = board.held_by(entity)
        if held:
            raise ToolError(f"You already hold task #{held[0].id}. Finish it before claiming another.")
        if task.status != "open":
            raise ToolError(f"Task #{task.id} is already {task.status} by {task.owner_name}.")
        task.status, task.owner, task.owner_name = "claimed", entity.id, entity.name
        change(entity, "status", "busy", "tool:claim_task", context)
        return f"You claimed task #{task.id}: {task.title}."

    def finish_task(entity: Entity, args: FinishTask, context: StepContext) -> str:
        """Finishes a claimed task with a note, and ends the run when every task is done."""
        task = board.find(args.task_id)
        if task.status != "claimed" or task.owner != entity.id:
            raise ToolError(f"Task #{task.id} isn't yours to finish; it is {task.status}.")
        task.status, task.note = "done", args.note.strip()
        change(entity, "status", "idle", "tool:finish_task", context)
        if all(other.status == "done" for other in board.tasks):
            context.end_game("team", "Every task on the board is done.")
        return f"Task #{task.id} is done: {task.title}."

    def read_board(entity: Entity, args: BaseModel, context: StepContext) -> str:
        """Returns the whole board."""
        return board.render()

    return [
        Tool("read_board", "See every task on the board, who holds it, and its status.", run=read_board, repeat=False),
        Tool("add_task", "Add a new task to the board for anyone to claim.", AddTask, add_task, public=True),
        Tool("claim_task", "Claim one open task to work on. You can hold one task at a time.", ClaimTask, claim_task),
        Tool(
            "finish_task",
            "Mark the task you hold as done, with a note on what you did.",
            FinishTask,
            finish_task,
            public=True,
            available=lambda entity: bool(board.held_by(entity)),
        ),
    ]


@register
class Workshop(Scenario):
    name = "workshop"
    description = "A small software team on a simulated clock: a shared task board used through tools, channels and DMs, and stand-ups where people can pass."
    params_type = WorkshopParams
    view = {
        "color_by": "status",
        "values": {
            "busy": {"label": "Busy", "color": "#F5A524"},
            "idle": {"label": "Idle", "color": "#8FD3FF"},
        },
    }

    def report(self, records: list) -> list[tuple[str, str]]:
        """Summarizes tool use, messages and passes from the log."""
        calls = [record for record in records if isinstance(record, ToolCalled)]
        messages = [record for record in records if isinstance(record, MessageSent)]
        passes = sum(isinstance(record, TurnPassed) for record in records)
        finished = sum(call.ok and call.tool == "finish_task" for call in calls)
        rows = [
            ("Tool calls", f"{sum(call.ok for call in calls)} worked, {sum(not call.ok for call in calls)} failed"),
            ("Tasks finished", str(finished)),
            ("Channel posts", str(sum(message.channel is not None for message in messages))),
            ("Direct messages", str(sum(message.channel is None for message in messages))),
            ("Passed turns", str(passes)),
        ]
        return rows

    def build(self, params: WorkshopParams, streams: Streams) -> World:
        """Creates the team, the task board, the channels and a workday on the clock."""
        if not 2 <= params.agents <= len(ROLES):
            raise ValueError(f"agents must be between 2 and {len(ROLES)}")
        clock = Clock(params.start, timedelta(minutes=params.minutes_per_step))
        board = TaskBoard()
        for title in STARTER_TASKS[: params.tasks]:
            board.add(title, "the plan")
        entities = []
        for index, name in enumerate(names_for(params.agents)):
            entity_id = f"a{index}"
            traits = big_five(streams, entity_id)
            entities.append(
                Entity(
                    id=entity_id,
                    name=name,
                    persona={"traits": traits, "role": ROLES[index]},
                    state={"status": "idle"},
                    components=[
                        Persona(f"{name} is {ROLES[index]} on a small team building {params.product}.", traits),
                        Instructions(
                            "The team works from a shared task board. Use your tools to read the board, claim a task, "
                            "and finish it with a note. Keep the team posted in #general, and message people directly "
                            "when you need something from them."
                        ),
                        TimeContext(clock),
                        CurrentWork(board),
                        Inbox(history=5, clock=clock),
                        RecentMemory(params.memory),
                    ],
                )
            )
        messaging = Messaging(
            entities,
            [Channel("#general"), Channel("#leads", private=True, members=[entity.id for entity in entities[:2]])],
            clock,
        )

        def intake(gm: GameMaster, step: StepRecord, context: StepContext) -> None:
            """Posts a user request in #general from code and adds it to the board, at set hours."""
            for hour, text, title in REQUESTS:
                if context.now().hour == hour:
                    task = board.add(title, "Support")
                    messaging.post(None, "#general", f"{text} I added it to the board as task #{task.id}.", context, "Support")

        def standup_time(context: StepContext) -> bool:
            """Returns whether the current hour is one of the stand-up hours."""
            return context.now().hour in params.standup_hours

        standup = Conversations(
            call_to_action="It's stand-up. Say what you did, what you'll do next, and anything blocking you, in one to three sentences.",
            kind="stand-up",
            memory="I was at stand-up with {others}.",
            order="random",
            allow_pass=True,
            rounds_before_pass=1,
            rounds=params.standup_rounds,
            end_when_all_pass=True,
        )
        game_master = GameMaster(
            Table(shuffle=False),
            phases=[
                Rules(intake, name="intake", commit=True),
                Meet(standup, name="stand-up", announce=True, commit=True, when=standup_time),
                UseTools(board_tools(board), max_calls=params.tool_calls, order="random", name="work", announce=True, commit=True),
                Post(messaging, name="chat", announce=True),
            ],
        )
        return World(entities, game_master, shared=[board, messaging], clock=clock)
