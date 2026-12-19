from dataclasses import dataclass
from typing import Literal

Kind = Literal["townsfolk", "outsider", "minion", "demon"]


@dataclass(frozen=True)
class Role:
    name: str
    kind: Kind
    ability: str

    @property
    def team(self) -> str:
        """Returns "good" for Townsfolk and Outsiders, and "evil" for Minions and the Demon."""
        return "good" if self.kind in ("townsfolk", "outsider") else "evil"


ROLES = {
    role.name: role
    for role in [
        Role("Washerwoman", "townsfolk", "You start knowing that 1 of 2 players is a particular Townsfolk."),
        Role("Librarian", "townsfolk", "You start knowing that 1 of 2 players is a particular Outsider, or that there are none."),
        Role("Investigator", "townsfolk", "You start knowing that 1 of 2 players is a particular Minion."),
        Role("Chef", "townsfolk", "You start knowing how many pairs of evil players sit next to each other."),
        Role("Empath", "townsfolk", "Each night, you learn how many of your 2 alive neighbours are evil."),
        Role("Fortune Teller", "townsfolk", "Each night, choose 2 players: you learn if either is the Demon. One good player registers as the Demon to you."),
        Role("Undertaker", "townsfolk", "Each night after the first, you learn which character died by execution today."),
        Role("Monk", "townsfolk", "Each night after the first, choose a player other than yourself: they are safe from the Demon tonight."),
        Role("Ravenkeeper", "townsfolk", "If you die at night, you choose a player and learn their character."),
        Role("Soldier", "townsfolk", "You are safe from the Demon."),
        Role("Virgin", "townsfolk", "The first time you are nominated, if the nominator is a Townsfolk, they are executed immediately."),
        Role("Slayer", "townsfolk", "Once per game, during the day, publicly choose a player: if they are the Demon, they die."),
        Role("Mayor", "townsfolk", "If only 3 players live and no execution occurs, your team wins. If you die at night, another player might die instead."),
        Role("Butler", "outsider", "Each night, choose a player other than yourself, your master: tomorrow, your vote only counts if your master votes too."),
        Role("Drunk", "outsider", "You do not know you are the Drunk. You think you are a Townsfolk, but your ability does not work."),
        Role("Recluse", "outsider", "You might register as evil and as a Minion or Demon, even if dead."),
        Role("Saint", "outsider", "If you die by execution, your team loses."),
        Role("Poisoner", "minion", "Each night, choose a player: they are poisoned tonight and tomorrow day, so their ability does not work."),
        Role("Spy", "minion", "Each night, you see the Grimoire: every player's character and status. You might register as good and as a Townsfolk or Outsider, even if dead."),
        Role("Scarlet Woman", "minion", "If there are 5 or more players alive and the Demon dies, you become the Demon."),
        Role("Baron", "minion", "There are extra Outsiders in play: two Townsfolk are replaced by Outsiders."),
        Role("Imp", "demon", "Each night after the first, choose a player: they die. If you kill yourself this way, a Minion becomes the Imp."),
    ]
}

SETUP = {
    5: (3, 0, 1, 1),
    6: (3, 1, 1, 1),
    7: (5, 0, 1, 1),
    8: (5, 1, 1, 1),
    9: (5, 2, 1, 1),
    10: (7, 0, 2, 1),
    11: (7, 1, 2, 1),
    12: (7, 2, 2, 1),
}


def of_kind(kind: Kind) -> list[str]:
    """Returns the names of every role of a kind, in a fixed order."""
    return [name for name, role in ROLES.items() if role.kind == kind]
