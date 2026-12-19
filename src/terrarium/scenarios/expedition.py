from terrarium.actions import FreeActions, Narrator
from terrarium.components import Instructions, Persona, RecentMemory
from terrarium.entity import Entity
from terrarium.game_master import GameMaster
from terrarium.interventions import Broadcast
from terrarium.rng import Streams
from terrarium.scenario import Params, Scenario, World, register
from terrarium.scenarios.common import big_five, names_for
from terrarium.spaces import Space

PREMISE = (
    "A small research expedition is stranded at a remote mountain station after a rockslide cut the only road. "
    "The radio works for a few minutes a day, food will last about a week, and the weather is turning."
)
ROLES = ["the expedition leader", "a geologist", "a medic", "a radio technician", "a cook", "a photographer"]


class ExpeditionParams(Params):
    agents: int = 4
    memory: int = 5
    storm_step: int = 3
    storm_warning: str = "The radio crackles: a severe storm will hit the station within a day."


@register
class Expedition(Scenario):
    name = "expedition"
    description = "Stranded researchers act freely; a narrator decides what actually happens."
    params_type = ExpeditionParams

    def build(self, params: ExpeditionParams, streams: Streams) -> World:
        """Creates the expedition members, a narrator that resolves their actions, and a storm warning."""
        if params.agents > len(ROLES):
            raise ValueError(f"agents must be at most {len(ROLES)}")
        entities = []
        for index, name in enumerate(names_for(params.agents)):
            entity_id = f"a{index}"
            traits = big_five(streams, entity_id)
            entities.append(
                Entity(
                    id=entity_id,
                    name=name,
                    persona={"traits": traits, "role": ROLES[index]},
                    components=[
                        Persona(f"{name} is {ROLES[index]}.", traits),
                        Instructions(PREMISE + " Work with the others to get everyone home safely."),
                        RecentMemory(params.memory),
                    ],
                )
            )
        game_master = GameMaster(
            Space(),
            actions=FreeActions(Narrator(PREMISE)),
            interventions=[Broadcast(params.storm_warning, start=params.storm_step, stop=params.storm_step)],
        )
        return World(entities, game_master)
