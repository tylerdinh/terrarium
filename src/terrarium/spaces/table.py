from terrarium.context import StepContext
from terrarium.entity import Entity
from terrarium.events import WorldSpec
from terrarium.spaces.base import Space


class Table(Space):
    kind = "text"

    def __init__(self, shuffle: bool = True):
        """Creates a space where everyone sits around one table and talks as a single group.

        Args:
            shuffle: Pick a new seeded speaking order every step; otherwise keep seat order.
        """
        self.shuffle = shuffle

    def describe(self) -> WorldSpec:
        """Returns a text world; the viewer seats entities in a ring in spawn order."""
        return WorldSpec(kind="text", layout={"table": True})

    def encounters(self, entities: list[Entity], context: StepContext) -> list[list[Entity]]:
        """Returns one group of every active entity, in this step's speaking order."""
        group = [entity for entity in entities if entity.active]
        if self.shuffle:
            context.streams.get("space", "table", context.t).shuffle(group)
        return [group] if len(group) > 1 else []
