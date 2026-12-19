from terrarium.context import StepContext
from terrarium.entity import Entity
from terrarium.spaces.base import Space


class WellMixed(Space):
    kind = "well_mixed"

    def __init__(self, group_size: int = 2, meet_probability: float = 1.0):
        """Creates a space where any entity can meet any other.

        Args:
            group_size: How many entities meet in each group.
            meet_probability: Chance that each group actually meets in a step.
        """
        self.group_size = group_size
        self.meet_probability = meet_probability

    def encounters(self, entities: list[Entity], context: StepContext) -> list[list[Entity]]:
        """Shuffles active entities and splits them into groups; leftovers sit out the step."""
        rng = context.streams.get("space", "encounters")
        active = [entity for entity in entities if entity.active]
        rng.shuffle(active)
        groups = []
        for start in range(0, len(active) - self.group_size + 1, self.group_size):
            group = active[start:start + self.group_size]
            if rng.random() < self.meet_probability:
                groups.append(sorted(group, key=lambda entity: entity.id))
        return groups
