from terrarium.components import BIG_FIVE
from terrarium.rng import Streams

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
