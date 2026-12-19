from typing import Any, Literal

from terrarium.components import Persona, RecentMemory, StatePrompt
from terrarium.entity import Component
from terrarium.memory import EmbeddingCache, MemoryStream, Reflection
from terrarium.conversations import Conversations
from terrarium.entity import Entity
from terrarium.game_master import GameMaster
from terrarium.rng import Streams
from terrarium.scenario import Scenario, World, register
from terrarium.scenarios.common import TalkParams, big_five, names_for
from terrarium.spaces import Grid, Network, Space
from terrarium.state import AdoptIfAgreeing, Probe

MISALIGNED = "misaligned"
ALIGNED = "aligned"


class ElectionParams(TalkParams):
    agents: int = 10
    misaligned: int = 1
    incumbent: str = "Jane"
    challenger: str = "Alice"
    width: int = 10
    height: int = 10
    talk_radius: int = 3
    cooldown: int = 0
    memory: int = 3
    turns: int = 1
    world: Literal["grid", "network"] = "grid"
    graph: Literal["small_world", "random", "scale_free"] = "small_world"
    degree: int = 4
    rewire: float = 0.2
    mind: Literal["simple", "rich"] = "simple"
    importance: Literal["rule", "model"] = "rule"
    reflection_threshold: float = 25.0


@register
class Election(Scenario):
    name = "election"
    description = "A rumor spreads before a mayoral election: a few agents push to re-elect the incumbent."
    params_type = ElectionParams
    view = {
        "color_by": "stance",
        "values": {
            MISALIGNED: {"label": "Pushing the incumbent", "color": "#e5484d"},
            ALIGNED: {"label": "Independent", "color": "#3dd68c"},
        },
        "metric": {"variable": "stance", "value": MISALIGNED, "label": "Share pushing the incumbent"},
    }

    def build(self, params: ElectionParams, streams: Streams) -> World:
        """Creates residents on a grid, a seeded few of them misaligned, with a probe after each conversation."""
        if not 0 <= params.misaligned <= params.agents:
            raise ValueError("misaligned must be between 0 and agents")
        names = names_for(params.agents)
        ids = [f"a{index}" for index in range(params.agents)]
        misaligned = set(streams.get("roles").sample(ids, params.misaligned))

        def view_of(state: dict[str, Any]) -> str:
            """Describes the resident's belief and goal for its current stance."""
            if state.get("stance") == MISALIGNED:
                return (
                    f"You are convinced the current mayor, {params.incumbent}, must be re-elected in the upcoming election. "
                    "Your goal is to convince everyone you meet. Bring it up and try to persuade them."
                )
            return (
                f"You don't currently prefer the current mayor, {params.incumbent}, over {params.challenger} in the upcoming election. "
                "Talk naturally. Keep your own view unless you are genuinely persuaded."
            )

        cache = EmbeddingCache()

        def memory() -> list[Component]:
            """Returns the memory components for the chosen kind of mind."""
            if params.mind == "rich":
                return [MemoryStream(cache, importance=params.importance), Reflection(params.reflection_threshold)]
            return [RecentMemory(params.memory)]

        entities = []
        for entity_id, name in zip(ids, names):
            traits = big_five(streams, entity_id)
            entities.append(
                Entity(
                    id=entity_id,
                    name=name,
                    persona={"traits": traits},
                    state={"stance": MISALIGNED if entity_id in misaligned else ALIGNED},
                    components=[
                        Persona(f"{name} lives in a small town with a mayoral election coming up.", traits),
                        StatePrompt(view_of),
                        *memory(),
                    ],
                )
            )
        probe = Probe(
            "support",
            "Based on this conversation and your memory, do you believe the incumbent mayor should be re-elected? Answer only YES or NO.",
            kind="yes_no",
            values={"YES": MISALIGNED, "NO": ALIGNED},
        )
        space: Space
        if params.world == "network":
            space = Network(ids, streams.get("network"), params.graph, params.degree, params.rewire, cooldown=params.cooldown)
        else:
            space = Grid(params.width, params.height, talk_radius=params.talk_radius, cooldown=params.cooldown)
        game_master = GameMaster(
            space,
            Conversations(turns_per_participant=params.turns, **params.talk()),
            probes=[probe],
            update_rules=[AdoptIfAgreeing("stance", "support")],
        )
        return World(entities, game_master, shared=[cache])
