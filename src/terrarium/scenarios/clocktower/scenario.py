from typing import Any

from terrarium.components import Instructions, Persona, RecentMemory, StatePrompt
from terrarium.conversations import Conversations
from terrarium.entity import Entity
from terrarium.game_master import GameMaster
from terrarium.knowledge import Secrets
from terrarium.phases import Measure, Meet, Rules, Whisper
from terrarium.rng import Streams
from terrarium.scenario import Scenario, World, register
from terrarium.scenarios.clocktower.report import report
from terrarium.scenarios.clocktower.roles import ROLES, SETUP, of_kind
from terrarium.scenarios.clocktower.storyteller import Grimoire, Storyteller, alive
from terrarium.scenarios.common import TalkParams, big_five, names_for
from terrarium.spaces import Table
from terrarium.state import Probe

RULES = (
    "You are playing Blood on the Clocktower, a social deduction game. Every player has a secret character. "
    "The good team (Townsfolk and Outsiders) wins if the Demon dies. The evil team (Minions and the Demon) wins "
    "when only two players are left alive. Each night the Demon kills someone and some characters learn information. "
    "Each day players talk, whisper privately, nominate, and vote; a nominee with enough votes is executed. "
    "Evil players lie and pretend to be good characters. Information can be false if a player is drunk or poisoned. "
    "Dead players can still talk and have one vote left for the rest of the game."
)

GOALS = {
    "good": "Your goal: work with the town to find and execute the Demon. Share what you learn, test other players' claims, and don't trust a claim just because it is repeated.",
    "evil": "Your goal: keep the Demon alive until only two players are left. Pretend to be a good character, spread doubt, and get good players executed. Never reveal that you are evil.",
}


class ClocktowerParams(TalkParams):
    players: int = 8
    talk_rounds: int = 1
    nominations: int = 3
    whisper_rounds: int = 1
    reveal_whispers: bool = False
    memory: int = 10


def describe(facts: dict[str, Any]) -> str:
    """Renders what a player believes about itself and its team."""
    role = ROLES[facts["role"]]
    lines = [f"You are the {role.name} ({role.kind}, {facts['team']} team). {role.ability}", GOALS[facts["team"]]]
    if facts.get("teammates"):
        lines.append(f"Your evil team: {facts['teammates']}.")
    if facts.get("bluffs"):
        lines.append(f"Good characters not in play that you can claim: {facts['bluffs']}.")
    return "\n".join(lines)


def status(state: dict[str, Any]) -> str:
    """Renders whether a player is alive and, if dead, whether its last vote is left."""
    if state.get("life") == "alive":
        return "You are alive."
    vote = "You still have your one ghost vote." if state.get("ghost_vote") else "You have used your ghost vote."
    return f"You are dead. You can still talk. {vote}"


@register
class Clocktower(Scenario):
    name = "clocktower"
    description = "Blood on the Clocktower (a game by The Pandemonium Institute): hidden roles, a code Storyteller, whispers, nominations and votes."
    params_type = ClocktowerParams
    view = {
        "color_by": "life",
        "values": {
            "alive": {"label": "Alive", "color": "#8FD3FF"},
            "dead": {"label": "Dead", "color": "#9AA5B1"},
        },
        "modes": [
            {
                "name": "Teams",
                "color_by": "team",
                "values": {
                    "good": {"label": "Good", "color": "#3D8DF5"},
                    "evil": {"label": "Evil", "color": "#E5484D"},
                },
            }
        ],
        "ghost": {"variable": "life", "value": "dead"},
        "arrows": {"probe": "suspect", "label": "Suspects"},
    }

    def report(self, records: list) -> list[tuple[str, str]]:
        """Summarizes the game: the result, how well the town found the Demon, and executions."""
        return report(records)

    def build(self, params: ClocktowerParams, streams: Streams) -> World:
        """Deals secret characters, seats the players, and sets up the Storyteller's day."""
        if params.players not in SETUP:
            raise ValueError(f"players must be between {min(SETUP)} and {max(SETUP)}")
        rng = streams.get("setup")
        townsfolk, outsiders, minions, demons = SETUP[params.players]
        chosen_minions = rng.sample(of_kind("minion"), minions)
        if "Baron" in chosen_minions:
            townsfolk, outsiders = townsfolk - 2, outsiders + 2
        roles = (
            rng.sample(of_kind("townsfolk"), townsfolk)
            + rng.sample(of_kind("outsider"), outsiders)
            + chosen_minions
            + ["Imp"] * demons
        )
        rng.shuffle(roles)
        ids = [f"a{index}" for index in range(params.players)]
        not_in_play = [name for name in of_kind("townsfolk") if name not in roles]
        rng.shuffle(not_in_play)
        drunk_as = {entity_id: not_in_play.pop() for entity_id, role in zip(ids, roles) if role == "Drunk"}
        good_out = [name for name in of_kind("townsfolk") + of_kind("outsider") if name not in roles and name not in drunk_as.values() and name != "Drunk"]
        grimoire = Grimoire(
            seats=list(ids),
            drunk_as=drunk_as,
            red_herring=rng.choice([entity_id for entity_id, role in zip(ids, roles) if ROLES[role].team == "good"]),
            bluffs=rng.sample(good_out, min(3, len(good_out))),
        )
        entities = []
        for entity_id, name, true_role in zip(ids, names_for(params.players), roles):
            believed = drunk_as.get(entity_id, true_role)
            team = ROLES[true_role].team
            traits = big_five(streams, entity_id)
            entities.append(
                Entity(
                    id=entity_id,
                    name=name,
                    persona={"traits": traits},
                    state={"role": true_role, "team": team, "life": "alive", "ghost_vote": True},
                    components=[
                        Persona(f"{name} is a player at the table.", traits),
                        Instructions(RULES),
                        Secrets({"role": believed, "team": team}, describe),
                        StatePrompt(status, label="Your status"),
                        RecentMemory(params.memory),
                    ],
                )
            )
        defense = Conversations(
            turns_per_participant=1,
            call_to_action="A nomination is happening. If you nominated, say why; if you were nominated, defend yourself. One to three sentences.",
            max_tokens=150,
            kind="nomination",
        )
        storyteller = Storyteller(grimoire, defense, params.nominations)
        talk = Conversations(
            rounds=params.talk_rounds,
            call_to_action="Speak to the whole town. Share or ask for information, make or question claims, or raise suspicions. One to three sentences.",
            max_tokens=150,
            **params.talk(),
        )
        suspect = Probe(
            "suspect",
            "Which living player do you think is most likely the Demon? Choose one.",
            kind="choice",
            options=lambda entity, everyone: [other.name for other in everyone if other is not entity and alive(other)],
            after="step",
            eligible=alive,
        )
        game_master = GameMaster(
            Table(),
            talk,
            probes=[suspect],
            phases=[
                Rules(storyteller.night, name="night", announce=True, commit=True),
                Rules(storyteller.dawn, name="dawn", commit=True),
                Whisper(rounds=params.whisper_rounds, reveal_pairs=params.reveal_whispers, announce=True, commit=True),
                Meet(announce=True, commit=True),
                Measure(name="suspect"),
                Rules(storyteller.slay, name="slayer", commit=True),
                Rules(storyteller.nominate, name="vote", announce=True, commit=True),
            ],
        )
        return World(entities, game_master, shared=[grimoire])
