from dataclasses import dataclass, field

from terrarium.log import EventLog
from terrarium.rng import Streams
from terrarium.scheduler import Scheduler


@dataclass
class StepContext:
    scheduler: Scheduler
    log: EventLog
    streams: Streams
    _scenes: dict[int, int] = field(default_factory=dict)

    def next_scene_id(self) -> str:
        """Returns a scene id unique within the run: s<step>-<n>, counting scenes from 0 in each step."""
        count = self._scenes.get(self.t, 0)
        self._scenes = {self.t: count + 1}
        return f"s{self.t}-{count}"

    @property
    def t(self) -> int:
        """Returns the current timestep."""
        return self.log.t
