from terrarium.context import StepContext
from terrarium.entity import Entity
from terrarium.events import WorldSpec


class Space:
    kind = "text"

    def describe(self) -> WorldSpec:
        """Returns the space's kind and static layout for the run header."""
        return WorldSpec(kind=self.kind)

    def place(self, entities: list[Entity], context: StepContext) -> None:
        """Puts entities into the space at the start of a run."""

    def move(self, entities: list[Entity], context: StepContext) -> None:
        """Lets the entities taking part this step move; spaces without movement do nothing."""

    def encounters(self, entities: list[Entity], context: StepContext) -> list[list[Entity]]:
        """Returns this step's groups of entities that meet; each entity is in at most one group."""
        return []

    def distance(self, group: list[Entity]) -> int:
        """Returns how far apart a meeting group is, in the space's own units."""
        return 0

    def get_state(self) -> dict:
        """Returns the space's changing state, for snapshots."""
        return {}

    def set_state(self, state: dict) -> None:
        """Restores the space's changing state from a snapshot."""

    def remove(self, entity: Entity) -> None:
        """Takes an entity out of the space immediately."""
