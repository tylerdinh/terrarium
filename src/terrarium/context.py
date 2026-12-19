from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING

from terrarium.log import EventLog
from terrarium.rng import Streams
from terrarium.scheduler import Scheduler

if TYPE_CHECKING:
    from terrarium.clock import Clock
    from terrarium.game_master import GameMaster


@dataclass
class StepContext:
    scheduler: Scheduler
    log: EventLog
    streams: Streams
    _scenes: dict[int, int] = field(default_factory=dict)
    game_master: GameMaster | None = None
    clock: Clock | None = None

    def next_scene_id(self) -> str:
        """Returns a scene id unique within the run: s<step>-<n>, counting scenes from 0 in each step."""
        count = self._scenes.get(self.t, 0)
        self._scenes = {self.t: count + 1}
        return f"s{self.t}-{count}"

    @property
    def t(self) -> int:
        """Returns the current timestep."""
        return self.log.t

    def now(self) -> datetime:
        """Returns the simulated date and time at the start of the current step.

        Raises:
            RuntimeError: If the world has no clock.
        """
        if self.clock is None:
            raise RuntimeError("this world has no clock; pass World(..., clock=Clock(...))")
        return self.clock.at(self.t)

    def end_game(self, winner: str, reason: str) -> None:
        """Ends the run after the current step, recording who won and why.

        Raises:
            RuntimeError: If the context has no Game Master.
        """
        if self.game_master is None:
            raise RuntimeError("this context has no Game Master")
        self.game_master.end(winner, reason, self)
