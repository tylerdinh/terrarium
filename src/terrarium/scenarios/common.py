from typing import Any, Literal

from terrarium.components import BIG_FIVE
from terrarium.rng import Streams
from terrarium.scenario import Params

NAMES = [
    "Ada", "Bruno", "Chloe", "Dev", "Esme", "Farid", "Greta", "Hugo",
    "Ines", "Jonah", "Kira", "Leo", "Mina", "Nico", "Opal", "Pavel",
    "Quinn", "Rosa", "Sami", "Tess", "Umar", "Vera", "Wren", "Yusuf",
]


def names_for(count: int) -> list[str]:
    """Returns distinct display names for a population.

    Raises:
        ValueError: If more names are needed than exist.
    """
    if not 1 <= count <= len(NAMES):
        raise ValueError(f"population must be between 1 and {len(NAMES)}")
    return NAMES[:count]


def big_five(streams: Streams, entity_id: str) -> dict[str, str]:
    """Draws a low, moderate or high level for each Big Five trait from the entity's own stream."""
    rng = streams.get("personas", entity_id)
    return {trait: rng.choice(["low", "moderate", "high"]) for trait in BIG_FIVE}


class TalkParams(Params):
    order: Literal["fixed", "random"] = "fixed"
    allow_pass: bool = False
    end_when_all_pass: bool = False
    avoid_repeats: bool = True

    def talk(self) -> dict[str, Any]:
        """Returns the turn-taking settings to pass to Conversations: speaking order, passing, early ending and repeat checks."""
        return {
            "order": self.order,
            "allow_pass": self.allow_pass,
            "end_when_all_pass": self.end_when_all_pass,
            "avoid_repeats": self.avoid_repeats,
        }
