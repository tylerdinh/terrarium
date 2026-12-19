import math
import random
from typing import Literal

from terrarium.context import StepContext
from terrarium.entity import Entity
from terrarium.events import WorldSpec
from terrarium.spaces.base import Space

Edge = tuple[str, str]
Kind = Literal["small_world", "random", "scale_free"]


def small_world(ids: list[str], degree: int, rewire: float, rng: random.Random) -> list[Edge]:
    """Builds a Watts-Strogatz graph: a ring where each node links to its nearest neighbors, then rewired.

    Args:
        ids: Node ids in ring order.
        degree: Neighbors per node before rewiring; rounded down to an even number.
        rewire: Chance that each edge is moved to a random other node.
        rng: The random stream.

    Returns:
        Undirected edges with no duplicates or self-loops.
    """
    n = len(ids)
    half = max(1, degree // 2)
    edges: set[tuple[int, int]] = set()
    for i in range(n):
        for step in range(1, half + 1):
            j = (i + step) % n
            if i != j:
                edges.add((min(i, j), max(i, j)))
    rewired: set[tuple[int, int]] = set()
    for i, j in sorted(edges):
        if rng.random() < rewire:
            choices = [k for k in range(n) if k != i and (min(i, k), max(i, k)) not in edges | rewired]
            if choices:
                k = rng.choice(choices)
                rewired.add((min(i, k), max(i, k)))
                continue
        rewired.add((i, j))
    return [(ids[i], ids[j]) for i, j in sorted(rewired)]


def random_graph(ids: list[str], degree: int, rng: random.Random) -> list[Edge]:
    """Builds an Erdős-Rényi graph whose expected degree is the given degree."""
    n = len(ids)
    p = min(1.0, degree / max(n - 1, 1))
    return [(ids[i], ids[j]) for i in range(n) for j in range(i + 1, n) if rng.random() < p]


def scale_free(ids: list[str], degree: int, rng: random.Random) -> list[Edge]:
    """Builds a Barabási-Albert graph where each new node attaches to degree/2 existing nodes by preferential attachment."""
    m = max(1, degree // 2)
    edges: list[tuple[int, int]] = []
    targets: list[int] = []
    for i in range(len(ids)):
        if i <= m:
            for j in range(i):
                edges.append((j, i))
                targets.extend([i, j])
            continue
        chosen: set[int] = set()
        while len(chosen) < m:
            chosen.add(rng.choice(targets))
        for j in sorted(chosen):
            edges.append((j, i))
            targets.extend([i, j])
    return [(ids[i], ids[j]) for i, j in edges]


def force_layout(ids: list[str], edges: list[Edge], rng: random.Random, iterations: int = 300) -> dict[str, list[float]]:
    """Places nodes in 3D with a seeded Fruchterman-Reingold layout, so the same seed gives the same picture.

    Args:
        ids: Node ids.
        edges: Undirected edges.
        rng: The random stream used for starting positions.
        iterations: Layout steps.

    Returns:
        Node id to [x, y, z], centered on the origin and scaled so the root-mean-square
        distance from the center is 1, with coordinates rounded for stable logs.
    """
    n = len(ids)
    if n == 0:
        return {}
    k = (8.0 / n) ** (1 / 3)
    pos = {node: [rng.uniform(-1, 1) for _ in range(3)] for node in ids}
    temperature = 0.5
    for _ in range(iterations):
        disp = {node: [0.0, 0.0, 0.0] for node in ids}
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                delta = [pa - pb for pa, pb in zip(pos[a], pos[b])]
                dist = max(math.sqrt(sum(d * d for d in delta)), 1e-4)
                force = k * k / dist
                for axis in range(3):
                    disp[a][axis] += delta[axis] / dist * force
                    disp[b][axis] -= delta[axis] / dist * force
        for a, b in edges:
            delta = [pa - pb for pa, pb in zip(pos[a], pos[b])]
            dist = max(math.sqrt(sum(d * d for d in delta)), 1e-4)
            force = dist * dist / k
            for axis in range(3):
                disp[a][axis] -= delta[axis] / dist * force
                disp[b][axis] += delta[axis] / dist * force
        for node in ids:
            length = max(math.sqrt(sum(d * d for d in disp[node])), 1e-9)
            step = min(length, temperature)
            for axis in range(3):
                pos[node][axis] += disp[node][axis] / length * step
        temperature *= 0.985
    center = [sum(pos[node][axis] for node in ids) / n for axis in range(3)]
    radius = math.sqrt(sum(sum((pos[node][axis] - center[axis]) ** 2 for axis in range(3)) for node in ids) / n) or 1.0
    return {node: [round((pos[node][axis] - center[axis]) / radius, 5) for axis in range(3)] for node in ids}


class Network(Space):
    kind = "network"

    def __init__(
        self,
        ids: list[str],
        rng: random.Random,
        kind: Kind = "small_world",
        degree: int = 4,
        rewire: float = 0.2,
        meet_probability: float = 1.0,
        cooldown: int = 0,
    ):
        """Creates a fixed social network; entities only meet their neighbors.

        Args:
            ids: Entity ids, which become the nodes.
            rng: The random stream used to build the graph and its layout.
            kind: "small_world" (Watts-Strogatz), "random" (Erdős-Rényi) or "scale_free" (Barabási-Albert).
            degree: Typical number of neighbors per node.
            rewire: Rewiring chance for small-world graphs.
            meet_probability: Chance that an entity seeks out a neighbor in a step.
            cooldown: Steps before the same pair can meet again; 0 allows meeting every step.
        """
        builders = {
            "small_world": lambda: small_world(ids, degree, rewire, rng),
            "random": lambda: random_graph(ids, degree, rng),
            "scale_free": lambda: scale_free(ids, degree, rng),
        }
        self.ids = list(ids)
        self.edges = builders[kind]()
        self.network_kind = kind
        self.layout = force_layout(self.ids, self.edges, rng)
        self.neighbors: dict[str, list[str]] = {node: [] for node in ids}
        for a, b in self.edges:
            self.neighbors[a].append(b)
            self.neighbors[b].append(a)
        self.meet_probability = meet_probability
        self.cooldown = cooldown
        self.last_met: dict[frozenset[str], int] = {}

    def describe(self) -> WorldSpec:
        """Returns the nodes, edges and stored 3D layout for the run header."""
        return WorldSpec(
            kind="network",
            layout={"graph": self.network_kind, "nodes": self.ids, "edges": [list(edge) for edge in self.edges], "positions": self.layout},
        )

    def encounters(self, entities: list[Entity], context: StepContext) -> list[list[Entity]]:
        """Pairs entities with random available neighbors, in a seeded random order."""
        rng = context.streams.get("space", "encounters")
        active = {entity.id: entity for entity in entities if entity.active}
        order = list(active)
        rng.shuffle(order)
        taken: set[str] = set()
        groups = []
        for node in order:
            if node in taken or rng.random() >= self.meet_probability:
                continue
            options = [
                other
                for other in self.neighbors.get(node, [])
                if other in active
                and other not in taken
                and context.t - self.last_met.get(frozenset((node, other)), -10**9) >= max(self.cooldown, 1)
            ]
            if not options:
                continue
            other = rng.choice(sorted(options))
            taken.update((node, other))
            self.last_met[frozenset((node, other))] = context.t
            groups.append(sorted([active[node], active[other]], key=lambda entity: entity.id))
        return groups

    def distance(self, group: list[Entity]) -> int:
        """Returns 1, since only neighbors meet."""
        return 1

    def get_state(self) -> dict:
        """Returns the remaining neighbors and when each pair last met."""
        return {
            "neighbors": {node: list(others) for node, others in self.neighbors.items()},
            "last_met": [[*sorted(pair), t] for pair, t in self.last_met.items()],
        }

    def set_state(self, state: dict) -> None:
        """Restores neighbors and meeting history."""
        self.neighbors = {node: list(others) for node, others in state["neighbors"].items()}
        self.last_met = {frozenset((a, b)): t for a, b, t in state["last_met"]}

    def remove(self, entity: Entity) -> None:
        """Cuts an entity off from its neighbors."""
        for other in self.neighbors.pop(entity.id, []):
            if entity.id in self.neighbors.get(other, []):
                self.neighbors[other].remove(entity.id)
