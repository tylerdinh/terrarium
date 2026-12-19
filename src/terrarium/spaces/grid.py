from terrarium.context import StepContext
from terrarium.entity import ActionSpec, Entity
from terrarium.events import Moved, Placed, WorldSpec
from terrarium.spaces.base import Space

MOVES = {"STAY": (0, 0), "UP": (-1, 0), "DOWN": (1, 0), "LEFT": (0, -1), "RIGHT": (0, 1)}
Tile = tuple[int, int]


def chebyshev(a: Tile, b: Tile) -> int:
    """Returns the grid distance between two tiles, counting a diagonal step as one."""
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def plural(count: int, word: str) -> str:
    """Returns a count with a singular or plural noun."""
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


class Grid(Space):
    kind = "grid"

    def __init__(
        self,
        width: int = 10,
        height: int = 10,
        view_radius: int = 3,
        talk_radius: int = 2,
        cooldown: int = 0,
        place_name: str = "the town square",
        call_to_action: str = "Where do you move next? Choose one direction.",
    ):
        """Creates a tile grid where entities walk one tile at a time and meet when close.

        Args:
            width: Number of columns.
            height: Number of rows.
            view_radius: How far an entity sees, in tiles.
            talk_radius: Largest distance at which two entities can meet.
            cooldown: Steps before the same pair can meet again; 0 allows meeting every step.
            place_name: What the grid is called in prompts.
            call_to_action: The question asked before each move.
        """
        self.width = width
        self.height = height
        self.view_radius = view_radius
        self.talk_radius = talk_radius
        self.cooldown = cooldown
        self.place_name = place_name
        self.call_to_action = call_to_action
        self.positions: dict[str, Tile] = {}
        self.last_met: dict[tuple[str, str], int] = {}

    def describe(self) -> WorldSpec:
        """Returns the grid's size for the run header."""
        return WorldSpec(kind="grid", layout={"width": self.width, "height": self.height})

    def place(self, entities: list[Entity], context: StepContext) -> None:
        """Puts every entity on its own random tile and logs where."""
        if len(entities) > self.width * self.height:
            raise ValueError("more entities than tiles")
        rng = context.streams.get("space", "place")
        tiles = rng.sample(range(self.width * self.height), len(entities))
        for entity, tile in zip(entities, tiles):
            self.positions[entity.id] = (tile // self.width, tile % self.width)
            context.log.emit(Placed, actor=entity.id, position=list(self.positions[entity.id]))

    def allowed_moves(self, entity: Entity) -> list[str]:
        """Returns the directions that stay on the grid and don't step onto an occupied tile."""
        row, col = self.positions[entity.id]
        occupied = set(self.positions.values())
        options = []
        for name, (dr, dc) in MOVES.items():
            target = (row + dr, col + dc)
            inside = 0 <= target[0] < self.height and 0 <= target[1] < self.width
            if name == "STAY" or (inside and target not in occupied):
                options.append(name)
        return options

    def view(self, entity: Entity, names: dict[str, str]) -> str:
        """Describes what an entity sees around it, in words."""
        row, col = self.positions[entity.id]
        lines = [f"You are in {self.place_name}, a {self.width} by {self.height} grid of tiles."]
        nearby = []
        for other_id, (other_row, other_col) in sorted(self.positions.items()):
            if other_id == entity.id or chebyshev((row, col), (other_row, other_col)) > self.view_radius:
                continue
            parts = []
            if other_row != row:
                parts.append(plural(abs(other_row - row), "tile") + (" up" if other_row < row else " down"))
            if other_col != col:
                parts.append(plural(abs(other_col - col), "tile") + (" to the left" if other_col < col else " to the right"))
            nearby.append(f"{names.get(other_id, other_id)} is " + " and ".join(parts) + ".")
        lines.append(" ".join(nearby) if nearby else "No one is within sight.")
        edges = []
        if row < self.view_radius:
            edges.append(f"The edge is {plural(row + 1, 'tile')} up.")
        if self.height - 1 - row < self.view_radius:
            edges.append(f"The edge is {plural(self.height - row, 'tile')} down.")
        if col < self.view_radius:
            edges.append(f"The edge is {plural(col + 1, 'tile')} to the left.")
        if self.width - 1 - col < self.view_radius:
            edges.append(f"The edge is {plural(self.width - col, 'tile')} to the right.")
        lines.extend(edges)
        return "\n".join(lines)

    def move(self, entities: list[Entity], context: StepContext) -> None:
        """Asks every entity taking part where to go, all at once, then resolves the moves in code.

        Entities that can only stay are not asked. Moves are applied in a seeded random
        order, repeatedly, so an entity can step into a tile another entity just left.
        A move whose target stays taken is blocked and the entity stays put.

        Args:
            entities: The entities taking part this step.
            context: The step's scheduler, log and random streams.
        """
        names = {entity.id: entity.name for entity in entities}
        movers = [entity for entity in entities if entity.active and entity.id in self.positions]
        options = {entity.id: self.allowed_moves(entity) for entity in movers}
        routines = {
            entity.id: entity.act(
                ActionSpec(
                    self.call_to_action,
                    kind="choice",
                    options=options[entity.id],
                    situation=self.view(entity, names),
                    purpose="move",
                    max_tokens=5,
                )
            )
            for entity in movers
            if options[entity.id] != ["STAY"]
        }
        choices = context.scheduler.run(routines)
        origins = {entity.id: self.positions[entity.id] for entity in movers}
        targets = {}
        for entity in movers:
            choice = choices.get(entity.id, "STAY")
            dr, dc = MOVES[choice]
            row, col = origins[entity.id]
            targets[entity.id] = (row + dr, col + dc)
        pending = [entity.id for entity in movers if targets[entity.id] != origins[entity.id]]
        context.streams.get("space", "resolve").shuffle(pending)
        moved = True
        while moved and pending:
            moved = False
            occupied = set(self.positions.values())
            for entity_id in list(pending):
                if targets[entity_id] not in occupied:
                    occupied.discard(self.positions[entity_id])
                    self.positions[entity_id] = targets[entity_id]
                    occupied.add(targets[entity_id])
                    pending.remove(entity_id)
                    moved = True
        for entity in movers:
            context.log.emit(
                Moved,
                actor=entity.id,
                choice=choices.get(entity.id, "STAY"),
                origin=list(origins[entity.id]),
                position=list(self.positions[entity.id]),
                blocked=entity.id in pending,
            )

    def encounters(self, entities: list[Entity], context: StepContext) -> list[list[Entity]]:
        """Pairs entities within talking range, closest pairs first, skipping pairs still cooling down."""
        active = [entity for entity in entities if entity.active and entity.id in self.positions]
        order = {entity.id: index for index, entity in enumerate(active)}
        candidates = []
        for i, a in enumerate(active):
            for b in active[i + 1:]:
                distance = chebyshev(self.positions[a.id], self.positions[b.id])
                key = (a.id, b.id)
                recent = key in self.last_met and context.t - self.last_met[key] < self.cooldown
                if distance <= self.talk_radius and not recent:
                    candidates.append((distance, order[a.id], order[b.id], a, b))
        candidates.sort(key=lambda candidate: candidate[:3])
        taken: set[str] = set()
        groups = []
        for _, _, _, a, b in candidates:
            if a.id in taken or b.id in taken:
                continue
            taken.update((a.id, b.id))
            self.last_met[(a.id, b.id)] = context.t
            groups.append([a, b])
        return groups

    def distance(self, group: list[Entity]) -> int:
        """Returns the largest grid distance between members of a group."""
        tiles = [self.positions[entity.id] for entity in group if entity.id in self.positions]
        return max((chebyshev(a, b) for i, a in enumerate(tiles) for b in tiles[i + 1:]), default=0)

    def get_state(self) -> dict:
        """Returns positions and when each pair last met."""
        return {
            "positions": {entity_id: list(tile) for entity_id, tile in self.positions.items()},
            "last_met": [[a, b, t] for (a, b), t in self.last_met.items()],
        }

    def set_state(self, state: dict) -> None:
        """Restores positions and meeting history."""
        self.positions = {entity_id: (tile[0], tile[1]) for entity_id, tile in state["positions"].items()}
        self.last_met = {(a, b): t for a, b, t in state["last_met"]}

    def remove(self, entity: Entity) -> None:
        """Takes an entity off the grid."""
        self.positions.pop(entity.id, None)
