from typing import Literal

from terrarium.components import Instructions, Persona, RecentMemory
from terrarium.conversations import Conversations
from terrarium.entity import Entity
from terrarium.game_master import GameMaster
from terrarium.phases import Meet, Move, Phase, Whisper
from terrarium.rng import Streams
from terrarium.scenario import Scenario, World, register
from terrarium.scenarios.common import TalkParams, big_five, names_for
from terrarium.spaces import Grid, Space, WellMixed


class ChatterParams(TalkParams):
    agents: int = 6
    topic: str = "what the town should plant in the community garden this spring"
    turns: int = 1
    memory: int = 3
    world: Literal["grid", "well_mixed"] = "grid"
    width: int = 10
    height: int = 10
    talk_radius: int = 2
    cooldown: int = 2
    whispers: bool = False
    reveal_whispers: bool = False


@register
class Chatter(Scenario):
    name = "chatter"
    description = "Townspeople wander a grid town square and chat about a shared topic when they meet."
    params_type = ChatterParams

    def build(self, params: ChatterParams, streams: Streams) -> World:
        """Creates townspeople with seeded Big Five personalities on a grid or in a well-mixed town."""
        entities = []
        for index, name in enumerate(names_for(params.agents)):
            traits = big_five(streams, f"a{index}")
            entities.append(
                Entity(
                    id=f"a{index}",
                    name=name,
                    persona={"traits": traits},
                    components=[
                        Persona(f"{name} lives in a small town.", traits),
                        Instructions(f"Talk naturally about {params.topic}. Share your own view and react to others."),
                        RecentMemory(params.memory),
                    ],
                )
            )
        space: Space = (
            Grid(params.width, params.height, talk_radius=params.talk_radius, cooldown=params.cooldown)
            if params.world == "grid"
            else WellMixed()
        )
        phases: list[Phase] | None = None
        if params.whispers:
            phases = [
                Move(announce=True),
                Whisper(reveal_pairs=params.reveal_whispers, announce=True, commit=True),
                Meet(announce=True),
            ]
        game_master = GameMaster(space, Conversations(turns_per_participant=params.turns, **params.talk()), phases=phases)
        return World(entities, game_master)
