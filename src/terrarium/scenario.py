import importlib
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, ConfigDict

from terrarium.clock import Clock
from terrarium.entity import Entity
from terrarium.game_master import GameMaster
from terrarium.rng import Streams


class Params(BaseModel):
    model_config = ConfigDict(extra="forbid")


@dataclass
class World:
    entities: list[Entity]
    game_master: GameMaster
    shared: list[Any] = field(default_factory=list)
    clock: Clock | None = None


class Scenario:
    name = ""
    description = ""
    params_type: type[Params] = Params
    view: dict = {}

    def report(self, records: list) -> list[tuple[str, str]] | None:
        """Summarizes a finished run of this scenario from its log, or returns None when the scenario has no report."""
        return None

    def build(self, params: Params, streams: Streams) -> World:
        """Creates the scenario's entities and Game Master.

        Args:
            params: The scenario's validated parameters.
            streams: The run's random streams; use named streams for every random choice.

        Returns:
            The world to simulate.
        """
        raise NotImplementedError


SCENARIOS: dict[str, Scenario] = {}


def register(scenario_type: type[Scenario]) -> type[Scenario]:
    """Registers a scenario class under its name so the command line can find it."""
    SCENARIOS[scenario_type.name] = scenario_type()
    return scenario_type


def get_scenario(name: str) -> Scenario:
    """Returns a registered scenario by name.

    Raises:
        KeyError: If no scenario has that name.
    """
    scenarios = all_scenarios()
    if name not in scenarios:
        raise KeyError(f"unknown scenario {name!r}; available: {', '.join(sorted(scenarios))}")
    return scenarios[name]


def all_scenarios() -> dict[str, Scenario]:
    """Loads the built-in scenarios and returns every registered scenario by name."""
    importlib.import_module("terrarium.scenarios")
    return dict(SCENARIOS)
