# Writing a scenario

A scenario is a class that builds entities and a Game Master from parameters. Register it and it is available to `terrarium run`.

```python
from terrarium.components import Instructions, Persona, RecentMemory
from terrarium.conversations import Conversations
from terrarium.entity import Entity
from terrarium.game_master import GameMaster
from terrarium.rng import Streams
from terrarium.scenario import Params, Scenario, World, register
from terrarium.scenarios.common import big_five, names_for
from terrarium.spaces import Grid


class CafeParams(Params):
    agents: int = 6
    topic: str = "whether the cafe should stay open late"


@register
class Cafe(Scenario):
    name = "cafe"
    description = "Regulars discuss a change at their cafe."
    params_type = CafeParams

    def build(self, params: CafeParams, streams: Streams) -> World:
        """Creates the regulars and a small grid cafe."""
        entities = []
        for index, name in enumerate(names_for(params.agents)):
            traits = big_five(streams, f"a{index}")
            entities.append(
                Entity(
                    id=f"a{index}",
                    name=name,
                    persona={"traits": traits},
                    components=[
                        Persona(f"{name} is a regular at the corner cafe.", traits),
                        Instructions(f"Talk about {params.topic}."),
                        RecentMemory(3),
                    ],
                )
            )
        return World(entities, GameMaster(Grid(6, 6, talk_radius=1), Conversations()))
```

Import the module in `terrarium/scenarios/__init__.py`, then run it:

```sh
uv run terrarium run cafe --steps 12 --set agents=8
```

## The pieces

- **Space**: `Grid` (movement and radius-based meetings), `Network` (neighbors on a generated social network), `WellMixed` (anyone meets anyone), or `Space()` for a text-only world.
- **Conversations**: pairs or groups talk in scenes; set `rounds` (how many times around), the call to action, and a discussion policy (see below).
- **FreeActions**: entities state free-text actions each step; pass `Narrator(premise)` to let the model decide outcomes.
- **State, probes and update rules**: give entities `state={...}`, add a `Probe` to measure a belief after conversations, and an update rule such as `AdoptIfAgreeing` to change state. Use `StatePrompt` so an entity's state shapes its prompt.
- **Memory**: `RecentMemory(n)` for cheap agents, or `MemoryStream` plus `Reflection` for rich ones. Share one `EmbeddingCache` and list it in `World(..., shared=[cache])` so snapshots include it.
- **Interventions**: `Broadcast(message, start=3)` or `Remove(choose, every=5)` run at the end of a step.

## Phases

A step runs the Game Master's phases in order. By default that's move, talk, act and measure. Pass `phases=` to define your own; each phase can `announce` itself in the log (the viewer groups activity under it) and `commit` when it ends, so later phases in the same step see its results.

```python
from terrarium.phases import Measure, Meet, Move, Rules, Whisper


def storyteller(gm, step, context):
    """Resolves night actions in code and tells each player what they learned."""
    for entity in step.taking_part:
        entity.observe("You learned that one of Alpha and Bravo is the Imp.")


GameMaster(
    space,
    phases=[
        Rules(storyteller, name="night", announce=True, commit=True),
        Whisper(rounds=2, reveal_pairs=False, announce=True, commit=True),
        Meet(announce=True),
        Measure(announce=True),
    ],
)
```

- `Move`, `Meet`, `Act` and `Measure` are the classic phases.
- `Whisper` lets entities choose someone to talk to privately. `reveal_pairs=True` tells everyone else who whispered with whom.
- `Rules` wraps your own code. Subclass `Phase` for anything with state; give it `get_state` and `set_state` for snapshots.

`chatter` shows phases and whispers: `uv run terrarium run chatter --set whispers=true --watch`.

## Tools, messages, time and discussions

These are for worlds where agents do things rather than only talk: work on shared state, write to each other, and follow a calendar. `uv run terrarium run workshop --watch` uses all of them.

### Tools

A `Tool` is a typed action that runs in code. Give it a name, a description, a Pydantic model of its arguments, and a function `run(entity, args, context) -> str` that returns the result the entity sees. Raise `ToolError` for a call that fails in the world; its message becomes the result.

```python
from pydantic import BaseModel, Field

from terrarium.knowledge import tell
from terrarium.tools import Tool, ToolError, UseTools


class Order(BaseModel):
    item: str = Field(description="What to buy.", examples=["bread", "coffee"])
    quantity: int = Field(ge=1, le=10)


def order(entity, args: Order, context):
    """Buys from the shop's stock, which lives in a shared object."""
    if stock.get(args.item, 0) < args.quantity:
        raise ToolError(f"Only {stock.get(args.item, 0)} {args.item} left.")
    stock[args.item] -= args.quantity
    return f"You bought {args.quantity} {args.item}."


tools = [
    Tool("order", "Buy something from the shop.", Order, order, public=True),
    Tool("close_shop", "Close the shop for the day.", run=close, available=lambda entity: entity.state["role"] == "owner"),
]
UseTools(tools, max_calls=2, announce=True, commit=True)
```

In a `UseTools` phase every eligible entity chooses a tool or `done` in one batch, then writes the arguments as JSON in a second batch; the prompt includes the tool's JSON Schema. Invalid JSON is retried by the scheduler and then skipped, and the failure is logged. Calls run one at a time in entity order (`order="random"` for a seeded order), so later calls see earlier effects. Each caller observes its own result; with `public=True` everyone else learns of successful calls too. `max_calls` lets an entity call several tools in one phase; later choices see earlier results. Mark lookups `repeat=False` (such as reading a board) so they aren't offered again in the same phase once used; small models otherwise keep looking instead of acting. Every call is logged as `tool_called`.

Keep the state tools change in an object listed in `World(..., shared=[...])` with `get_state` and `set_state`, so snapshots include it. A tool can end the run with `context.end_game(winner, reason)`. Field `examples` help models, and the fake backend uses them to write valid arguments.

### Messages

`Messaging` holds channels and direct messages, independent of the space. Give entities an `Inbox` so they see unread messages before each decision.

```python
from terrarium.messaging import Channel, Inbox, Messaging, Post

messaging = Messaging(entities, [Channel("#general"), Channel("#owners", private=True, members=["a0", "a1"])], clock)
phases = [..., Post(messaging, announce=True)]
world = World(entities, game_master, shared=[messaging], clock=clock)
```

In a `Post` phase each entity may send one message: it chooses a channel, a person or no message, then writes. Scenario code can send messages too, with `messaging.post(None, "#general", text, context, "Support")` or `messaging.direct(sender, [recipient], text, context)`. Messages arrive at the next commit and are logged as `message_sent`, private for direct messages and private channels. A writer whose message mostly copies one of the world's recent messages is asked once more (`avoid_repeats=False` turns that off).

### Time

A `Clock` gives the run a calendar: `Clock("2026-03-03T09:00", timedelta(hours=1))`. Pass it as `World(..., clock=clock)` so the run header records it and the viewer shows the time. `TimeContext(clock)` tells an entity "It is Tuesday 3 March 2026, 14:00." before each decision, and `context.now()` gives scenario code the current `datetime`. A phase can run only at some times with `when`:

```python
Meet(standup, name="stand-up", announce=True, when=lambda context: context.now().hour == 9)
```

### Discussion policies

`Conversations` takes a policy for group discussions. The defaults keep the classic behavior.

```python
Conversations(order="random", allow_pass=True, rounds=3, end_when_all_pass=True)
```

- `order`: `"fixed"` (group order) or `"random"` (a seeded shuffle per scene).
- `allow_pass`: a speaker may reply PASS, or nothing, to stay silent. Passes are logged as `turn_passed`, not as utterances.
- `rounds`: how many times around the group.
- `end_when_all_pass`: end a scene early after a round in which everyone passed.
- `rounds_before_pass`: rounds everyone must speak in before passing is allowed, such as 1 for a stand-up.
- `avoid_repeats` (on by default): a speaker whose reply mostly copies a line already said that step is asked once more.

## Running agents on different models

A `Router` sends each model request to a named backend by the first rule that matches its owner (the entity id, or a key like `resolve:a3`) and purpose, both glob patterns. Build one in Python and pass it to `Simulation`:

```python
from pathlib import Path

from terrarium.backends import Router, Rule, make_backend
from terrarium.simulation import Simulation

router = Router(
    {
        "qwen": make_backend("hf", model="Qwen/Qwen3-4B-Instruct-2507"),
        "gpt": make_backend("openai", model="gpt-5.5-mini"),
    },
    rules=[Rule("gpt", owner="a[0-3]"), Rule("gpt", purpose="probe:*")],
    default="qwen",
)
Simulation("cafe", router, steps=12, out_dir=Path("runs")).run()
```

Every model_call event records the backend that answered, with its tokens and seconds; `terrarium usage <run>` totals them. From the command line, the same router is `--backend hf --model Qwen/Qwen3-4B-Instruct-2507 --backend-for 'a[0-3]=openai:gpt-5.5-mini' --backend-for 'purpose:probe:*=openai:gpt-5.5-mini'`.

## Rules that keep runs reproducible

- Draw every random choice from a named stream: `streams.get("roles")`, never the `random` module.
- Don't call the model from components; return or yield model requests (`ask`, `ask_all`).
- Anything with changing state needs `get_state` and `set_state` so snapshots, resume and branching work.

## Coloring agents in the viewer

Set `view` on the scenario to color agents by a state variable:

```python
view = {
    "color_by": "stance",
    "values": {"for": {"label": "For", "color": "#3dd68c"}, "against": {"label": "Against", "color": "#e5484d"}},
}
```
