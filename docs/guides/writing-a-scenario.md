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
- **Conversations**: pairs or groups talk in scenes; set `turns_per_participant` and the call to action.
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
        entity.observe("You learned that one of Ada and Bruno is the Imp.")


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
